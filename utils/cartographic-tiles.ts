import { visibleClusterKeys, type ClusterDetails, type ClusterKind, type ClusterRegion } from './map-clusters'

export type TileCoords = { x: number; y: number; z: number }
export type WorldBounds = { minX: number; maxX: number; minZ: number; maxZ: number }
const defaultColors: Record<ClusterKind, string> = { vegetation: '#83ab65', fruit: '#f0d283', path: '#e2c29a', rail: '#e59467' }

/** CRS.Simple projection is (world X, -world Z) * 2^zoom. Tile y is signed. */
export function tileWorldBounds(coords: TileCoords, tileSize = 256): WorldBounds {
  const scale = 2 ** coords.z
  const side = tileSize / scale
  return { minX: coords.x * side, maxX: (coords.x + 1) * side, minZ: -(coords.y + 1) * side, maxZ: -coords.y * side }
}

function intersects(a: WorldBounds, b: WorldBounds) {
  return a.minX <= b.maxX && a.maxX >= b.minX && a.minZ <= b.maxZ && a.maxZ >= b.minZ
}
const worldBounds = (worldSize: number): WorldBounds => ({ minX: 0, minZ: 0, maxX: worldSize, maxZ: worldSize })

/** The chosen shard owns the source position, not every vertex. Fetch neighboring
 * shards whose source positions could contribute a segment/footprint or marker. */
export function tileClusterKeys(region: ClusterRegion, coords: TileCoords, tileSize = 256): string[] {
  const box = tileWorldBounds(coords, tileSize)
  if (box.maxX <= 0 || box.minX >= region.worldSize || box.maxZ <= 0 || box.minZ >= region.worldSize) return []
  // CE geometry and vegetation cells extend at most 64 m from source position;
  // add a CSS-pixel symbol/stroke halo at this zoom (DPR-independent).
  const margin = 64 + 5 / 2 ** coords.z
  return visibleClusterKeys(region, { minX: box.minX - margin, maxX: box.maxX + margin, minZ: box.minZ - margin, maxZ: box.maxZ + margin })
}

export type TileRenderOptions = { worldSize: number; tileSize?: number; dpr?: number; colors?: Partial<Record<ClusterKind, string>>; vegetationPoints?: readonly { x: number; z: number }[]; vegetationRadius?:number; compactPoints?: boolean }

export function renderClusterTile(ctx: CanvasRenderingContext2D, coords: TileCoords, details: readonly ClusterDetails[], kinds: readonly ClusterKind[], options: TileRenderOptions) {
  const size = options.tileSize ?? 256
  const dpr = options.dpr ?? 1
  const bounds = tileWorldBounds(coords, size)
  const scale = 2 ** coords.z
  const world = worldBounds(options.worldSize)
  const px = (x: number) => (x - bounds.minX) * scale
  const py = (z: number) => (bounds.maxZ - z) * scale
  const colors = { ...defaultColors, ...options.colors }
  const enabled = new Set(kinds)
  const halo = 5 / scale
  const visible = { minX: bounds.minX - halo, maxX: bounds.maxX + halo, minZ: bounds.minZ - halo, maxZ: bounds.maxZ + halo }
  const pointsVisible = (points: [number, number][]) => {
    const xs=points.map(p=>p[0]), zs=points.map(p=>p[1])
    return intersects(visible,{minX:Math.min(...xs),maxX:Math.max(...xs),minZ:Math.min(...zs),maxZ:Math.max(...zs)})
  }
  ctx.save()
  try {
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    ctx.clearRect(0, 0, size, size)
    if (!intersects(bounds, world)) return
    // Clip to tile AND actual map extent, notably non-divisible southern/eastern edges.
    const left = Math.max(0, px(0)), top = Math.max(0, py(world.maxZ))
    const right = Math.min(size, px(world.maxX)), bottom = Math.min(size, py(0))
    if (left >= right || top >= bottom) return
    ctx.beginPath(); ctx.rect(left, top, right-left, bottom-top); ctx.clip()
    if (enabled.has('vegetation')) {
      ctx.fillStyle = colors.vegetation
      if (options.vegetationPoints !== undefined) {
        ctx.globalAlpha=.8
        for (const p of options.vegetationPoints) {
          if (!pointsVisible([[p.x,p.z]])) continue
          ctx.beginPath(); ctx.arc(px(p.x),py(p.z),Math.max(.45,Math.min(2,options.vegetationRadius??1.25)),0,Math.PI*2); ctx.fill()
        }
      } else for (const shard of details) for (const row of shard.vegetation) {
        const x2=Math.min(world.maxX,row.x+64), z2=Math.min(world.maxZ,row.z+64)
        if (!row.count || !intersects(visible,{minX:row.x,maxX:x2,minZ:row.z,maxZ:z2})) continue
        ctx.globalAlpha=Math.min(.38,.08+Math.log1p(row.count)/22)
        ctx.fillRect(px(row.x),py(z2),(x2-row.x)*scale,(z2-row.z)*scale)
      }
    }
    // Draw only actual model geometry at all supported detail zooms. Do not
    // connect road/rail placement markers or enlarge their world footprints.
    ctx.lineJoin='round'; ctx.lineCap='round'
    for (const kind of ['path','rail','fruit'] as const) {
      if (!enabled.has(kind)) continue
      ctx.fillStyle=colors[kind]; ctx.strokeStyle=colors[kind]
      for (const shard of details) for (const point of shard.points) {
        if (point.kind!==kind) continue
        if (point.sampleAxis) {
          if (!pointsVisible(point.sampleAxis)) continue
          // Independent dashed schematic sample axes, centred at published
          // placement origins. Not exact endpoints/rail/road geometry.
          const [a,b]=point.sampleAxis
          ctx.beginPath();ctx.moveTo(px(a[0]),py(a[1]));ctx.lineTo(px(b[0]),py(b[1]))
          ctx.globalAlpha=.72;ctx.lineWidth=coords.z<=-2 ? .9 : 1.3
          ctx.setLineDash([2,2]);ctx.stroke();ctx.setLineDash([])
        } else if (point.footprint || point.straightFootprint) {
          const ring=point.straightFootprint ?? point.footprint![0]
          if (!pointsVisible(ring)) continue
          ctx.beginPath()
          ctx.moveTo(px(ring[0][0]),py(ring[0][1]))
          for (const [x,z] of ring.slice(1)) ctx.lineTo(px(x),py(z))
          ctx.closePath(); ctx.globalAlpha=.65; ctx.fill()
          ctx.globalAlpha=.85; ctx.lineWidth=1; ctx.stroke()
        } else if (point.segment) {
          if (!pointsVisible(point.segment)) continue
          const [a,b]=point.segment
          ctx.beginPath(); ctx.moveTo(px(a[0]),py(a[1])); ctx.lineTo(px(b[0]),py(b[1]))
          ctx.globalAlpha=.8; ctx.lineWidth=2; ctx.stroke()
        } else {
          if (!pointsVisible([[point.x,point.z]])) continue
          const radius=options.compactPoints ? (kind==='fruit'?(coords.z<=-2 ? .8 : 1.75):(coords.z<=-2?1:1.6)) : kind==='fruit'?3:2.5
          ctx.beginPath(); ctx.arc(px(point.x),py(point.z),radius,0,Math.PI*2)
          ctx.globalAlpha=options.compactPoints ? (kind==='fruit'&&coords.z<=-2 ? .46 : .65) : .8; ctx.fill()
          if(!options.compactPoints){ctx.lineWidth=1;ctx.stroke()}
        }
      }
    }
  } finally { ctx.restore() }
}

type Consumer<T> = { resolve: (value: T) => void; reject: (error: unknown) => void; cleanup: () => void }
type LoadEntry<T> = { key: string; controller: AbortController; consumers: Set<Consumer<T>>; started: boolean }
function aborted() { return new DOMException('Tile load cancelled','AbortError') }

/** One cache per manifest revision/region. Shared pending loads with bounded
 * concurrency and strict LRU. Last departing consumer cancels its request. */
export class ClusterTileShardCache<T=ClusterDetails> {
  private values = new Map<string, T>()
  private pending = new Map<string, LoadEntry<T>>()
  private queued: LoadEntry<T>[] = []
  private active = 0
  private readonly maxEntries: number
  private readonly maxConcurrent: number
  constructor(private readonly load: (key:string,signal:AbortSignal)=>Promise<T>, maxEntries=48, maxConcurrent=6) {
    this.maxEntries=Math.max(1,Math.floor(maxEntries)); this.maxConcurrent=Math.max(1,Math.floor(maxConcurrent))
  }
  get(key: string, signal?: AbortSignal): Promise<T> {
    if (signal?.aborted) return Promise.reject(aborted())
    const cached=this.values.get(key)
    if (cached) { this.values.delete(key); this.values.set(key,cached); return Promise.resolve(cached) }
    let entry=this.pending.get(key)
    if (!entry) {
      entry={key,controller:new AbortController(),consumers:new Set(),started:false}
      this.pending.set(key,entry); this.queued.push(entry)
    }
    const selected=entry
    const promise=new Promise<T>((resolve,reject)=>{
      const cancel=()=>{
        selected.consumers.delete(consumer); consumer.cleanup(); reject(aborted())
        if (!selected.consumers.size) this.cancel(selected)
      }
      const consumer={resolve,reject,cleanup:()=>signal?.removeEventListener('abort',cancel)}
      selected.consumers.add(consumer)
      signal?.addEventListener('abort',cancel,{once:true})
      if (signal?.aborted) cancel()
    })
    this.pump()
    return promise
  }
  private cancel(entry:LoadEntry<T>) {
    if (this.pending.get(entry.key)===entry) this.pending.delete(entry.key)
    if (!entry.started) this.queued=this.queued.filter(item=>item!==entry)
    entry.controller.abort()
    for (const consumer of entry.consumers) { consumer.cleanup(); consumer.reject(aborted()) }
    entry.consumers.clear()
  }
  clear() {
    this.values.clear()
    for (const entry of [...this.pending.values()]) this.cancel(entry)
    this.queued=[]
  }
  private pump() {
    while (this.active<this.maxConcurrent && this.queued.length) {
      const entry=this.queued.shift()!
      if (entry.controller.signal.aborted) continue
      entry.started=true; this.active++
      // Call loader in a microtask to catch synchronous errors as well.
      Promise.resolve().then(()=>{
        if (entry.controller.signal.aborted) throw aborted()
        return this.load(entry.key,entry.controller.signal)
      }).then(value=>{
        if (!entry.controller.signal.aborted && this.pending.get(entry.key)===entry) {
          this.values.set(entry.key,value)
          while(this.values.size>this.maxEntries) this.values.delete(this.values.keys().next().value!)
          for (const consumer of entry.consumers) { consumer.cleanup(); consumer.resolve(value) }
        }
      }).catch(error=>{
        for (const consumer of entry.consumers) { consumer.cleanup(); consumer.reject(error) }
      }).finally(()=>{
        if (this.pending.get(entry.key)===entry) this.pending.delete(entry.key)
        entry.consumers.clear(); this.active--; this.pump()
      })
    }
  }
}
