/** Current CE configured point-centre hulls, not physical geometry. */
export const lootExtentSchema = 'dayz-ce-loot-extents-v1'
export const lootExtentRevision = '7d5a0298ed1382d36e1d95c86f4b88b981961a5f'
export type LootExtentCell = { url: string; count: number; sha256: string }
export type LootExtentManifest = {
  schema: typeof lootExtentSchema; revision: string; region: 'chernarus'; worldSize: 15360; cellSize: 2048
  maxReach: number; count: number; cells: Record<string, LootExtentCell>
}
export type LootExtentFeature = {
  id: number; className: string; x: number; y: number; z: number; angle: number
  pointCount: number; yMin: number; yMax: number; hull: [number, number][]
}
export type LootExtentShard = { schema: typeof lootExtentSchema; revision: string; region: 'chernarus';cellX:number;cellZ:number;features: LootExtentFeature[] }
type R = Record<string, unknown>
const obj=(x:unknown):x is R=>!!x&&typeof x==='object'&&!Array.isArray(x)
const num=(x:unknown):x is number=>typeof x==='number'&&Number.isFinite(x)
const int=(x:unknown):x is number=>num(x)&&Number.isSafeInteger(x)
const pos=(x:unknown):x is number=>num(x)&&x>=0&&x<=15360
const grid=(x:number)=>Math.min(Math.floor(x/2048),7)
function fail():never{throw Error('Invalid CE loot extent data')}
export function parseLootExtentManifest(value:unknown):LootExtentManifest {
  if(!obj(value)||value.schema!==lootExtentSchema||value.revision!==lootExtentRevision||value.region!=='chernarus'||value.worldSize!==15360||value.cellSize!==2048||
    !int(value.maxReach)||value.maxReach<1||value.maxReach>100||!int(value.count)||value.count<0||!obj(value.cells))return fail()
  const cells:Record<string,LootExtentCell>={};let total=0
  for(const [key,c] of Object.entries(value.cells)){
    if(!/^([0-7]):([0-7])$/.test(key)||!obj(c)||!int(c.count)||c.count<1||typeof c.sha256!=='string'||!/^[a-f0-9]{64}$/.test(c.sha256))return fail()
    const [x,z]=key.split(':');if(c.url!==`/maps/loot-extents/chernarus/x${x}/z${z}.json`)return fail()
    cells[key]={url:c.url,count:c.count,sha256:c.sha256};total+=c.count
  }
  if(total!==value.count)return fail()
  return {schema:lootExtentSchema,revision:lootExtentRevision,region:'chernarus',worldSize:15360,cellSize:2048,maxReach:value.maxReach,count:value.count,cells}
}
export function visibleLootExtentKeys(m:LootExtentManifest,box:{minX:number;maxX:number;minZ:number;maxZ:number}):string[]{
  const keys:string[]=[]
  for(let x=Math.max(0,grid(box.minX-m.maxReach));x<=Math.min(7,grid(box.maxX+m.maxReach));x++){
    for(let z=Math.max(0,grid(box.minZ-m.maxReach));z<=Math.min(7,grid(box.maxZ+m.maxReach));z++){
      const k=x+':'+z;if(m.cells[k])keys.push(k)
    }
  }return keys
}
export function parseLootExtentShard(value:unknown,m:LootExtentManifest,key:string):LootExtentShard{
  const c=m.cells[key], [x,z]=key.split(':').map(Number)
  if(!c||!obj(value)||value.schema!==lootExtentSchema||value.revision!==m.revision||value.region!=='chernarus'||
    value.cellX!==x||value.cellZ!==z||!Array.isArray(value.features)||value.features.length!==c.count)return fail()
  const ids=new Set<number>(),features:LootExtentFeature[]=[]
  for(const f of value.features){
    if(!obj(f)||!int(f.id)||f.id<0||ids.has(f.id)||typeof f.className!=='string'||!f.className.startsWith('Land_')||
       !pos(f.x)||!pos(f.z)||grid(f.x)!==x||grid(f.z)!==z||!num(f.y)||!num(f.angle)||!int(f.pointCount)||f.pointCount<3||!num(f.yMin)||!num(f.yMax)||f.yMin>f.yMax||!Array.isArray(f.hull)||f.hull.length<3||f.hull.length>f.pointCount)return fail()
    const hull:[number,number][]=[];const X=f.x,Z=f.z
    for(const p of f.hull){
      if(!Array.isArray(p)||p.length!==2||!pos(p[0])||!pos(p[1])||Math.hypot(p[0]-X,p[1]-Z)>m.maxReach)return fail()
      hull.push([p[0],p[1]])
    }
    const seen=new Set(hull.map(p=>p.join(':')))
    if(seen.size!==hull.length||hull.some((p,i)=>{
      const q=hull[(i+1)%hull.length],r=hull[(i+2)%hull.length]
      return (q[0]-p[0])*(r[1]-q[1])-(q[1]-p[1])*(r[0]-q[0])<=0
    }))return fail()
    ids.add(f.id);features.push({id:f.id,className:f.className,x:X,y:f.y,z:Z,angle:f.angle,pointCount:f.pointCount,yMin:f.yMin,yMax:f.yMax,hull})
  }
  return {schema:lootExtentSchema,revision:m.revision,region:'chernarus',cellX:x,cellZ:z,features}
}
