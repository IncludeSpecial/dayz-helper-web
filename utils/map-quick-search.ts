import {namedSpawnAnchors,parseSpawnAnchors} from './map-place-labels.ts'

export const quickSearchRegion='chernarus'
export const quickSearchUrl='/maps/data/chernarus-quick-search.json'
export type QuickSearchPoint={x:number;z:number;category:string;label:string;detail?:string;displayLabel?:string;eventGroup?:string}
export type QuickSearchKind='area'|'water'|'fuel'|'water-infra'|'event'
export type QuickSearchEntry={id:string;kind:QuickSearchKind;title:string;aliases:string[];point:QuickSearchPoint}
export type QuickSearchRegion='chernarus'|'livonia'|'sakhal'|'nasdara'
type CompanionRegion=Exclude<QuickSearchRegion,'chernarus'>
type LegacyMetadata={schema:'dayz-ce-quick-search-v1';region:'chernarus';revision:string;sourceHashes:{points:string;anchors:string}}
type RegionalMetadata={schema:'dayz-ce-quick-search-v2';region:CompanionRegion;revision:string;sourceHashes:{points:string}}
type QuickSearchMetadata=LegacyMetadata|RegionalMetadata
export type QuickSearchIndex=QuickSearchMetadata&{entries:QuickSearchEntry[]}
type QuickWireEntry={kind:QuickSearchKind;point:QuickSearchPoint;anchor?:{id:string;name:string}}
export type QuickSearchWire=QuickSearchMetadata&{entries:QuickWireEntry[]}
export type QuickSearchHit=QuickSearchEntry&{distance:number;rank:number}
const world=15360
const worldSizes:Record<QuickSearchRegion,number>={chernarus:15360,livonia:12800,sakhal:15360,nasdara:16384}
export function isQuickSearchRegion(region:string):region is QuickSearchRegion{return Object.hasOwn(worldSizes,region)}
export function quickSearchHasAreas(region:string){return region==='chernarus'||region==='livonia'}
export function quickSearchAsset(region:QuickSearchRegion){return `/maps/data/${region}-quick-search.json`}
const revision='7d5a0298ed1382d36e1d95c86f4b88b981961a5f'
const expectedCounts:Record<QuickSearchKind,number>={area:17,water:79,fuel:19,'water-infra':76,event:83}
const companionCounts:Record<CompanionRegion,Record<QuickSearchKind,number>>={
 livonia:{area:16,water:35,fuel:9,'water-infra':27,event:140},
 sakhal:{area:0,water:0,fuel:10,'water-infra':31,event:351},
 nasdara:{area:0,water:0,fuel:29,'water-infra':46,event:263},
}
const companionSourceHashes:Record<CompanionRegion,string>={
 livonia:'e77a366a41352203ae720c5610c12882ae9874c9fba6664046a8c5b94a1685a0',
 sakhal:'f52d2214ed42704fff2f9f80a9bdcfb3d7f7f5d1d96dde0b1dcdbd1a6d654ce1',
 nasdara:'c61e32e8633ce2f2bcacdfdfeb3500139149942fa6eda19b4b236c7bddbdc7b9',
}
const groups:QuickSearchKind[]=['area','water','fuel','water-infra','event']
export const quickSearchGroupLabel:Record<QuickSearchKind,string>={
 area:'Районы спавна CE',water:'Водяные колонки CE',fuel:'Заправочные сооружения CE','water-infra':'Водная инфраструктура CE · не питьевые источники',event:'Возможные события CE',
}
export const quickSearchDescription:Record<QuickSearchKind,string>={
 area:'Ориентир группы спавна, не центр населённого пункта',
 water:'Настроенная колонка CE, наличие воды не гарантировано',
 fuel:'Заправочное сооружение CE, наличие топлива не гарантировано',
 'water-infra':'Водная инфраструктура, не питьевой источник',
 event:'Возможное событие CE, появление не гарантировано',
}
// The two vanilla cistern variants of this exact Nasdara CE event inherit
// the game's Well behavior. These are possible truck sites, never pump
// entries or proof of a truck/water being present on a particular server.
function isNasdaraWaterTruck(region:string,entry:Pick<QuickSearchEntry,'kind'|'point'>){
 return region==='nasdara'&&entry.kind==='event'&&entry.point.detail==='StaticWaterTruck'
}
export function quickSearchEntryDescription(region:string,entry:Pick<QuickSearchEntry,'kind'|'point'>):string{
 return isNasdaraWaterTruck(region,entry)
  ?'Возможная позиция водовоза CE, наличие на сервере не гарантировано'
  :quickSearchDescription[entry.kind]
}
const normalize=(value:string)=>value.normalize('NFKC').toLocaleLowerCase('ru-RU').replaceAll('ё','е').trim().replace(/\s+/gu,' ')
const services:Record<'water'|'fuel'|'water-infra',string[]>={
 water:['вода','колонка','водяная колонка','water','well','pump'],
 fuel:['топливо','заправка','АЗС','fuel','gas station'],
 'water-infra':['вода','водная инфраструктура','water infrastructure'],
}
const extraAreaAliases:Record<string,string[]>={ 'ce:Solnechny':['Solnichniy','Solnichny','Solnechny'] }
function pointKey(point:QuickSearchPoint){return [point.category,point.eventGroup??point.detail??point.label,point.x,point.z].join(':')}
function assertHash(value:unknown):value is string{return typeof value==='string'&&/^[a-f0-9]{64}$/.test(value)}
function isPoint(p:unknown,region:QuickSearchRegion):p is QuickSearchPoint{
 const size=worldSizes[region]
 if(!p||typeof p!=='object')return false
 const value=p as QuickSearchPoint
 return Number.isFinite(value.x)&&value.x>=0&&value.x<=size&&Number.isFinite(value.z)&&value.z>=0&&value.z<=size&&typeof value.label==='string'&&value.label.length>0&&value.label.length<=180&&typeof value.category==='string'&&['detail','displayLabel','eventGroup'].every(key=>{const v=value[key as 'detail'|'displayLabel'|'eventGroup'];return v===undefined||typeof v==='string'&&v.length<=200})
}
/** Only the existing exact CE-derived points/medoids, no new coordinates. */
export function buildQuickSearchIndex(pointsData:{revision:string;points:QuickSearchPoint[]},anchorData:unknown,sourceHashes:LegacyMetadata['sourceHashes']):QuickSearchWire{
 if(pointsData.revision!==revision||(anchorData as {revision?:string})?.revision!==revision)throw new Error('Unexpected CE revision')
 const anchors=parseSpawnAnchors(anchorData,'chernarus',world)
 const sourceByKey=new Map(pointsData.points.map(point=>[pointKey(point),point]))
 const entries:QuickWireEntry[]=[]
 for(const anchor of anchors){
  const point=sourceByKey.get(pointKey(anchor.point!))
  if(!point||point.label!==anchor.point!.label)throw new Error('Anchor missing from existing point index')
  entries.push({kind:'area',anchor:{id:anchor.id,name:anchor.name},point})
 }
 const seen=new Set<string>()
 for(const point of pointsData.points){
  const kind=point.category==='events'&&point.eventGroup&&point.displayLabel?'event':(['water','fuel','water-infra'].includes(point.category)?point.category as 'water'|'fuel'|'water-infra':null)
  if(!kind)continue
  const key=pointKey(point)
  if(seen.has(key))continue
  seen.add(key)
  entries.push({kind,point})
 }
 const wire:QuickSearchWire={schema:'dayz-ce-quick-search-v1',region:'chernarus',revision,sourceHashes,entries}
 parseQuickSearchIndex(wire,'chernarus')
 return wire
}
/** Other regions reuse original exact coordinates; Livonia medoids come from named CE
 * spawn groups already in the full index. Unlabelled worlds gain no synthetic anchors.
 * Generic events retain published class/detail and are possible positions, not live sightings. */
export function buildRegionalQuickSearchIndex(pointsData:{revision:string;points:QuickSearchPoint[]},region:CompanionRegion,pointsHash:string):QuickSearchWire{
 if(region!=='livonia'&&region!=='sakhal'&&region!=='nasdara'||pointsData.revision!==revision||pointsHash!==companionSourceHashes[region])throw new Error('Unexpected CE region or revision/hash')
 const anchors=namedSpawnAnchors(pointsData.points)
 const sourceByKey=new Map(pointsData.points.map(point=>[pointKey(point),point]))
 const entries:QuickWireEntry[]=[]
 for(const anchor of anchors){
  const point=sourceByKey.get(pointKey(anchor.point!))
  if(!point||point.label!==anchor.point!.label)throw new Error('Anchor missing from existing point index')
  entries.push({kind:'area',anchor:{id:anchor.id,name:anchor.name},point})
 }
 const seen=new Set<string>()
 for(const point of pointsData.points){
  const kind=point.category==='events'&&point.detail?'event':(['water','fuel','water-infra'].includes(point.category)?point.category as 'water'|'fuel'|'water-infra':null)
  if(!kind)continue
  const key=pointKey(point)
  if(seen.has(key))continue
  seen.add(key);entries.push({kind,point})
 }
 const wire:QuickSearchWire={schema:'dayz-ce-quick-search-v2',region,revision,sourceHashes:{points:pointsHash},entries}
 parseQuickSearchIndex(wire,region)
 return wire
}
/** Fail closed on wrong region or undesired source/category; never silently present infrastructure as wells. */
export function parseQuickSearchIndex(raw:unknown,region:string):QuickSearchIndex{
 const data=raw as QuickSearchWire|null
 if(!data||!isQuickSearchRegion(region)||data.region!==region||data.revision!==revision||!Array.isArray(data.entries))throw new Error('Invalid quick-search index')
 const legacy=region==='chernarus'
 if(legacy?(data.schema!=='dayz-ce-quick-search-v1'||!assertHash(data.sourceHashes?.points)||!assertHash(data.sourceHashes?.anchors)):(data.schema!=='dayz-ce-quick-search-v2'||data.sourceHashes?.points!==companionSourceHashes[region]))throw new Error('Invalid quick-search metadata')
 const counts={...(legacy?expectedCounts:companionCounts[region])}
 if(data.entries.length!==Object.values(counts).reduce((a,b)=>a+b,0))throw new Error('Unexpected quick-search category counts')
 const ids=new Set<string>(),keys=new Set<string>()
 const entries:QuickSearchEntry[]=[]
 for(const entry of data.entries){
  if(!entry||!groups.includes(entry.kind)||!isPoint(entry.point,region))throw new Error('Invalid quick-search entry')
  const {kind,point,anchor}=entry
  if(kind==='area'&&(!anchor||typeof anchor.id!=='string'||!anchor.id.startsWith('ce:')||anchor.id.length>100||typeof anchor.name!=='string'||!anchor.name||anchor.name.length>100||!['fresh','hop','travel'].includes(point.category)||!point.detail?.endsWith('группа CE: '+anchor.id.slice(3))||(!legacy&&!point.label.endsWith(' · '+anchor.name)))||kind==='event'&&(point.category!=='events'||(legacy?(!point.eventGroup||!point.displayLabel):!point.detail))||!['area','event'].includes(kind)&&point.category!==kind)throw new Error('Wrong quick-search category')
  if(kind!=='area'&&anchor!==undefined)throw new Error('Unexpected spawn anchor')
  const id=kind==='area'?anchor!.id:pointKey(point)
  const title=kind==='area'?anchor!.name:point.displayLabel??point.label
  // Livonia uses only source label components, e.g. Topolin / Тополин; no guessed settlements.
  const aliases=kind==='area'?[anchor!.name,anchor!.id.slice(3),...(legacy?(extraAreaAliases[anchor!.id]??[]):anchor!.name.split(' · ').filter(part=>part!=='восток'&&part!=='запад'))]:kind==='event'?(isNasdaraWaterTruck(region,entry)?['вода']:[]):services[kind]
  const key=kind+':'+pointKey(point)
  if(keys.has(key)||ids.has(id))throw new Error('Duplicate quick-search point')
  keys.add(key);ids.add(id);counts[kind]--
  entries.push({kind,point,id,title,aliases:[...new Set(aliases)]})
 }
 if(Object.values(counts).some(count=>count!==0))throw new Error('Unexpected quick-search category counts')
 return {...data,entries}
}
export function findQuickSearchHits(index:QuickSearchIndex,query:string,center:{x:number;z:number},perGroup=5):{kind:QuickSearchKind;hits:QuickSearchHit[]}[]{
 const q=normalize(query)
 if(q.length<2)return []
 const hits:QuickSearchHit[]=[]
 for(const entry of index.entries){
  const terms=[entry.title,...entry.aliases,entry.point.label,entry.point.eventGroup,entry.point.detail].filter((v):v is string=>typeof v==='string').map(normalize)
  const rank=terms.includes(q)?0:terms.some(term=>term.startsWith(q))?1:terms.some(term=>term.includes(q))?2:3
  if(rank<3)hits.push({...entry,distance:Math.hypot(entry.point.x-center.x,entry.point.z-center.z),rank})
 }
 return groups.map(kind=>({kind,hits:hits.filter(hit=>hit.kind===kind).sort((a,b)=>a.rank-b.rank||a.distance-b.distance||a.id.localeCompare(b.id)).slice(0,perGroup)})).filter(group=>group.hits.length)
}
/** Rounded north-up map bearing from an explicit origin; X is east, Z is
 * north. Coincident or invalid positions have no direction. This is not a
 * route, magnetic compass reading, or in-game GPS conversion. */
export function mapBearingDegrees(origin:{x:number;z:number},target:{x:number;z:number}):number|null{
 const dx=target.x-origin.x,dz=target.z-origin.z
 if(!Number.isFinite(dx)||!Number.isFinite(dz)||(dx===0&&dz===0))return null
 return Math.round((Math.atan2(dx,dz)*180/Math.PI+360)%360)%360
}
/** Find the nearest configured pump and fuel structure from an existing, named
 * spawn-group medoid. Distances are independent of the current map centre and
 * never imply server availability or a route. Non-potable water infrastructure
 * is a distinct category and is intentionally excluded.
 */
export function findNearestQuickServices(index:QuickSearchIndex,anchor:QuickSearchEntry):QuickSearchHit[]{
 if(!quickSearchHasAreas(index.region)||anchor.kind!=='area')return []
 const origin=index.entries.find(entry=>entry.kind==='area'&&entry.id===anchor.id&&entry.point.x===anchor.point.x&&entry.point.z===anchor.point.z)
 if(!origin)return []
 return (['water','fuel'] as const).flatMap(kind=>{
  const hit=index.entries.filter(entry=>entry.kind===kind).map(entry=>({...entry,distance:Math.hypot(entry.point.x-origin.point.x,entry.point.z-origin.point.z),rank:0})).sort((a,b)=>a.distance-b.distance||a.id.localeCompare(b.id))[0]
  return hit?[hit]:[]
 })
}
/** A stale in-flight response is never returned even if the request ignores abort. */
export function createQuickSearchLoader(fetcher:typeof fetch=fetch){
 let epoch=0,controller:AbortController|undefined,pending:Promise<QuickSearchIndex|null>|undefined,activeRegion:QuickSearchRegion|undefined
 const cache=new Map<QuickSearchRegion,QuickSearchIndex>()
 function reset(){epoch++;controller?.abort();controller=undefined;pending=undefined;activeRegion=undefined}
 function load(region:string):Promise<QuickSearchIndex|null>{
  if(!isQuickSearchRegion(region)){reset();return Promise.resolve(null)}
  if(activeRegion!==region){reset();activeRegion=region}
  const cached=cache.get(region)
  if(cached)return Promise.resolve(cached)
  if(pending)return pending
  const requestId=++epoch
  controller=new AbortController()
  const signal=controller.signal
  const promise=(async()=>{
   try{
    const response=await fetcher(quickSearchAsset(region),{signal})
    if(!response.ok)throw new Error('Quick search unavailable')
    const result=parseQuickSearchIndex(await response.json(),region)
    if(requestId!==epoch||signal.aborted||activeRegion!==region)return null
    cache.set(region,result)
    return result
   }catch(error){if(requestId!==epoch||signal.aborted)return null;throw error}
  })()
  pending=promise
  void promise.then(()=>{if(pending===promise)pending=undefined},()=>{if(pending===promise)pending=undefined})
  return promise
 }
 return {load,reset}
}
