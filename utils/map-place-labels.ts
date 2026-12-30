export type NamedSpawnPoint={x:number;z:number;category:string;label:string;detail?:string}
export type PlaceAnchor={id:string;name:string;x:number;z:number;source:'spawn'|'reference';point?:NamedSpawnPoint}
export type ScreenRect={left:number;top:number;right:number;bottom:number}
/** Select one actual medoid per complete named source group. Fresh origins
 * are preferred; hop/travel duplicates do not distort the representative.
 * Never average to an unobserved point or choose a viewport-nearest outlier. */
export function namedSpawnAnchors(points:Iterable<NamedSpawnPoint>):PlaceAnchor[]{
 const groups=new Map<string,{point:NamedSpawnPoint;name:string;priority:number}[]>()
 const priorities:Record<string,number>={fresh:0,hop:1,travel:2}
 for(const point of points){
  if(!(point.category in priorities)||!Number.isFinite(point.x)||!Number.isFinite(point.z))continue
  const group=point.detail?.match(/группа CE:\s*(.+)$/u)?.[1]?.trim()
  const name=point.label.match(/^Спавн: [^·]+ · (.+)$/u)?.[1]?.trim()
  if(!group||!name||name.length>100)continue
  const entries=groups.get(group)??[]
  entries.push({point,name,priority:priorities[point.category]});groups.set(group,entries)
 }
 return [...groups.entries()].sort((a,b)=>a[0].localeCompare(b[0])).map(([id,entries])=>{
  const priority=Math.min(...entries.map(e=>e.priority))
  const candidates=[...new Map(entries.filter(e=>e.priority===priority).map(e=>[e.point.x+':'+e.point.z,e])).values()]
  const cost=(a:typeof candidates[number])=>candidates.reduce((sum,b)=>sum+Math.hypot(a.point.x-b.point.x,a.point.z-b.point.z),0)
  const {point,name}=candidates.sort((a,b)=>cost(a)-cost(b)||a.point.x-b.point.x||a.point.z-b.point.z)[0]
  return {id:'ce:'+id,name,x:point.x,z:point.z,source:'spawn',point}
 })
}
export function parseSpawnAnchors(value:unknown,region:string,world:number):PlaceAnchor[]{
 const data=value as {schema?:unknown;region?:unknown;revision?:unknown;anchors?:unknown}|null
 if(!data||data.schema!=='dayz-ce-spawn-labels-v1'||data.region!==region||typeof data.revision!=='string'||!Array.isArray(data.anchors)||data.anchors.length>200)throw new Error('Invalid CE spawn labels')
 const ids=new Set<string>()
 return data.anchors.map(value=>{
  const a=value as PlaceAnchor
  if(!a||typeof a.id!=='string'||!a.id.startsWith('ce:')||ids.has(a.id)||typeof a.name!=='string'||!a.name||a.name.length>100||a.source!=='spawn'||!Number.isFinite(a.x)||!Number.isFinite(a.z)||a.x<0||a.z<0||a.x>world||a.z>world||!a.point||a.point.x!==a.x||a.point.z!==a.z||!['fresh','hop','travel'].includes(a.point.category)||typeof a.point.label!=='string'||typeof a.point.detail!=='string')throw new Error('Invalid CE spawn anchor')
  ids.add(a.id);return a
 })
}
const overlaps=(a:ScreenRect,b:ScreenRect)=>a.left<b.right&&a.right>b.left&&a.top<b.bottom&&a.bottom>b.top
export function placeLabelRect(x:number,y:number,width:number,height:number,viewport:{width:number;height:number},occupied:readonly ScreenRect[]):ScreenRect|null {
 const gap=12
 const candidates=[
  {left:x+gap,top:y-height/2},{left:x-width-gap,top:y-height/2},
  {left:x-width/2,top:y-height-gap},{left:x-width/2,top:y+gap},
 ]
 for(const candidate of candidates){
  const rect={...candidate,right:candidate.left+width,bottom:candidate.top+height}
  if(rect.left<4||rect.top<4||rect.right>viewport.width-4||rect.bottom>viewport.height-4||occupied.some(b=>overlaps(rect,b)))continue
  return rect
 }
 return null
}
