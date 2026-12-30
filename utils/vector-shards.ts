// Independent Leaflet CRS.Simple viewport loading. No geographic projection.
export const VECTOR_SHARD_SCHEMA = 'dayz-ce-shards-v1' as const
export type VectorPoint = { sourceIndex: number; x: number; z: number; category: string; label: string; detail?: string; displayLabel?: string; eventGroup?: string; radius?: number }
export type VectorCategory = { id: string; label: string; color: string; count: number }
export type VectorCell = { x: number; z: number; count: number; bytes: number; url: string }
export type WorldBounds = { west: number; south: number; east: number; north: number }
export type VectorRegion = {
  region: string
  revision: string
  pointDataSha256: string
  worldSize: number
  cellSize: number
  columns: number
  rows: number
  pointCount: number
  maxRadius: number
  categories: VectorCategory[]
  tierOverlay: unknown
  legacyUrl: string
  noticeUrl: string
  license: string
  attribution: string
  cells: Record<string,VectorCell>
}
export type VectorManifest = {
  schema: typeof VECTOR_SHARD_SCHEMA
  fingerprint: string
  coordinateSpace: 'dayz-world-meters-southwest'
  cellSize: number
  regions: Record<string,VectorRegion>
}

const regionSet = new Set(['chernarus','livonia','sakhal','nasdara'])
const isSha256 = (value: unknown) => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value)
const isInt = (value: unknown): value is number => typeof value === 'number' && Number.isInteger(value)
export function parseVectorRegion(manifest: unknown, region: string, expectedWorldSize: number): VectorRegion | null {
  if (!regionSet.has(region) || !manifest || typeof manifest !== 'object') return null
  const root = manifest as VectorManifest
  if (root.schema !== VECTOR_SHARD_SCHEMA || root.coordinateSpace !== 'dayz-world-meters-southwest' || !isSha256(root.fingerprint)) return null
  const info = root.regions?.[region]
  if (!info || info.region !== region || typeof info.revision !== 'string' || !isSha256(info.pointDataSha256) || info.worldSize !== expectedWorldSize ||
      !isInt(info.cellSize) || info.cellSize <= 0 || info.columns !== Math.ceil(info.worldSize/info.cellSize) ||
      info.columns !== info.rows || info.columns > 512 || !isInt(info.pointCount) || info.pointCount < 0 ||
      !Array.isArray(info.categories) || !info.cells || typeof info.cells !== 'object' ||
      typeof info.maxRadius !== 'number' || !Number.isFinite(info.maxRadius) || info.maxRadius < 0) return null
  for (const [key,cell] of Object.entries(info.cells)) {
    if (!cell || !isInt(cell.x) || !isInt(cell.z) || key !== cell.x+':'+cell.z ||
        cell.x < 0 || cell.z < 0 || cell.x >= info.columns || cell.z >= info.rows ||
        !isInt(cell.count) || cell.count < 1 || cell.count > info.pointCount || !isInt(cell.bytes) || cell.bytes < 1 ||
        cell.url !== '/maps/vector/'+region+'/x'+cell.x+'/z'+cell.z+'.json') return null
  }
  return info
}

export function viewportShardCells(region: VectorRegion, viewport: WorldBounds): VectorCell[] {
  const { west,south,east,north } = viewport
  const size=region.worldSize
  if (![west,south,east,north].every(Number.isFinite) || east < west || north < south ||
      east < 0 || north < 0 || west > size || south > size) return []
  const cellIndex=(metres:number)=>Math.max(0,Math.min(region.columns-1,Math.floor(metres/region.cellSize)))
  const result: VectorCell[]=[]
  for(let x=cellIndex(west);x<=cellIndex(east);x++)for(let z=cellIndex(south);z<=cellIndex(north);z++){
    const cell=region.cells[x+':'+z]
    if(cell)result.push(cell)
  }
  return result
}

export function pointIntersectsViewport(point: VectorPoint, viewport: WorldBounds): boolean {
  const radius=point.radius??0
  return point.x+radius>=viewport.west && point.x-radius<=viewport.east &&
    point.z+radius>=viewport.south && point.z-radius<=viewport.north
}

type ShardResponse = { schema: string; region: string; revision: string; pointDataSha256: string; x:number; z:number; points:VectorPoint[] }

export function parseVectorShard(raw: unknown, region: VectorRegion, cell: VectorCell): VectorPoint[] {
  if (!raw || typeof raw!=='object') throw new Error('Malformed viewport shard')
  const shard=raw as ShardResponse
  if(shard.schema!==VECTOR_SHARD_SCHEMA || shard.region!==region.region || shard.revision!==region.revision ||
    shard.pointDataSha256!==region.pointDataSha256 || shard.x!==cell.x || shard.z!==cell.z ||
    !Array.isArray(shard.points) || shard.points.length!==cell.count) throw new Error('Viewport shard revision or count mismatch')
  const seen=new Set<number>()
  const categories=new Set(region.categories.map(c=>c.id))
  for(const p of shard.points){
    if(!p || !isInt(p.sourceIndex)||p.sourceIndex<0||p.sourceIndex>=region.pointCount||seen.has(p.sourceIndex)||
      !Number.isFinite(p.x)||p.x<0||p.x>region.worldSize||!Number.isFinite(p.z)||p.z<0||p.z>region.worldSize||
      !categories.has(p.category)||typeof p.label!=='string'||
      (p.detail!==undefined&&typeof p.detail!=='string')||
      (p.displayLabel!==undefined&&(typeof p.displayLabel!=='string'||p.displayLabel.length<1||p.displayLabel.length>2000))||
      (p.eventGroup!==undefined&&(p.category!=='events'||typeof p.eventGroup!=='string'||! /^[A-Za-z0-9_]{1,128}$/.test(p.eventGroup)))||
      (p.radius!==undefined&&(!Number.isFinite(p.radius)||p.radius<0||p.radius>region.maxRadius)))throw new Error('Invalid viewport point')
    seen.add(p.sourceIndex)
  }
  return shard.points
}

export function createVectorViewportLoader({ fetchImpl = globalThis.fetch, maxCachedCells = 64, concurrency = 4 }: {
  fetchImpl?: typeof fetch
  maxCachedCells?: number
  concurrency?: number
} = {}) {
  if (!isInt(maxCachedCells)||maxCachedCells<0||!isInt(concurrency)||concurrency<1)throw new Error('Invalid viewport loader settings')
  const cache=new Map<string,VectorPoint[]>()
  function getCached(key:string) {
    const found=cache.get(key)
    if(found){cache.delete(key);cache.set(key,found)}
    return found
  }
  function putCached(key:string,value:VectorPoint[]){
    if(!maxCachedCells)return
    cache.set(key,value)
    while(cache.size>maxCachedCells)cache.delete(cache.keys().next().value!)
  }
  async function load(region:VectorRegion,viewport:WorldBounds,options:{signal?:AbortSignal;categories?:ReadonlySet<string>}={}) {
    const cells=viewportShardCells(region,viewport)
    const result=new Map<number,VectorPoint>()
    let next=0
    let requests=0
    const totalBytes=cells.reduce((sum,c)=>sum+c.bytes,0)
    async function worker(){
      while(next<cells.length){
        options.signal?.throwIfAborted()
        const cell=cells[next++]
        // A data revision change invalidates every cached shard.
        const key=region.pointDataSha256+':'+cell.url
        let points=getCached(key)
        if(!points){
          requests++
          const url=cell.url+'?v='+encodeURIComponent(region.pointDataSha256)
          const res=await fetchImpl(url,{signal:options.signal})
          if(!res.ok)throw new Error('Viewport shard HTTP '+res.status)
          points=parseVectorShard(await res.json(),region,cell)
          options.signal?.throwIfAborted()
          putCached(key,points)
        }
        for(const point of points){
          if((!options.categories||options.categories.has(point.category))&&pointIntersectsViewport(point,viewport))
            result.set(point.sourceIndex,point)
        }
      }
    }
    await Promise.all(Array.from({length:Math.min(concurrency,cells.length)},worker))
    options.signal?.throwIfAborted()
    return {points:[...result.values()].sort((a,b)=>a.sourceIndex-b.sourceIndex),cells:cells.length,requests,totalBytes}
  }
  return {load,clear:()=>cache.clear(),cacheSize:()=>cache.size}
}
