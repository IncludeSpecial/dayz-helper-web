export type VegetationPoint = {x:number;z:number;kind:number}
export type VegetationRegion = {worldSize:number;cellSize:2048;count:number;cells:Record<string,{url:string;count:number;sha256:string}>}
export type VegetationManifest = {revision:string;regions:Record<string,VegetationRegion>}
type Obj=Record<string,unknown>
const obj=(value:unknown):value is Obj=>!!value&&typeof value==='object'&&!Array.isArray(value)
const n=(value:unknown):value is number=>typeof value==='number'&&Number.isSafeInteger(value)&&value>=0
const hash=(value:unknown):value is string=>typeof value==='string'&&/^[a-f0-9]{64}$/.test(value)
const fail=():never=>{throw new Error('Invalid CE vegetation data')}
export function parseVegetationManifest(value:unknown, terrains:ReadonlyArray<{id:string;size:number}>):VegetationManifest {
 if(!obj(value)||value.schema!=='dayz-ce-vegetation-v1'||typeof value.revision!=='string'||value.precision!==.1||!obj(value.regions))return fail()
 const regions:VegetationManifest['regions']={}
 for(const terrain of terrains) {
   const raw=value.regions[terrain.id]
   if(raw===undefined)continue
   if(!obj(raw)||raw.worldSize!==terrain.size||raw.cellSize!==2048||!n(raw.count)||!obj(raw.cells))return fail()
   const cells:VegetationRegion['cells']={}
   let total=0
   for(const [key,cell] of Object.entries(raw.cells)) {
     const [x,z]=key.split(':').map(Number)
     if(!/^\d+:\d+$/.test(key)||x>=Math.ceil(terrain.size/2048)||z>=Math.ceil(terrain.size/2048)||!obj(cell)||!n(cell.count)||!hash(cell.sha256)||cell.url!=='/maps/vegetation/'+terrain.id+'/x'+x+'/z'+z+'.json')return fail()
     total+=cell.count;cells[key]={url:cell.url,count:cell.count,sha256:cell.sha256}
   }
   if(total!==raw.count)return fail()
   regions[terrain.id]={worldSize:terrain.size,cellSize:2048,count:raw.count,cells}
 }
 return {revision:value.revision,regions}
}
export function parseVegetationShard(value:unknown,revision:string,region:string,spec:VegetationRegion,key:string):VegetationPoint[] {
 const [cellX,cellZ]=key.split(':').map(Number)
 if(!obj(value)||value.schema!=='dayz-ce-vegetation-v1'||value.revision!==revision||value.region!==region||value.precision!==.1||value.cellX!==cellX||value.cellZ!==cellZ||!Array.isArray(value.points)||value.points.length!==spec.cells[key]?.count)return fail()
 return value.points.map(point=>{
   if(!Array.isArray(point)||point.length!==3||!point.every(n)||point[2]>4)return fail()
   const x=point[0]/10,z=point[1]/10
   if(x>spec.worldSize||z>spec.worldSize||x<cellX*2048||x>(cellX+1)*2048||z<cellZ*2048||z>(cellZ+1)*2048)return fail()
   return {x,z,kind:point[2]}
 })
}
export function vegetationKeys(region:VegetationRegion,box:{minX:number;maxX:number;minZ:number;maxZ:number}) {
 const keys:string[]=[]
 const max=Math.ceil(region.worldSize/2048)-1
 for(let x=Math.max(0,Math.floor(box.minX/2048));x<=Math.min(max,Math.floor(box.maxX/2048));x++)
  for(let z=Math.max(0,Math.floor(box.minZ/2048));z<=Math.min(max,Math.floor(box.maxZ/2048));z++)
   if(region.cells[x+':'+z])keys.push(x+':'+z)
 return keys
}
