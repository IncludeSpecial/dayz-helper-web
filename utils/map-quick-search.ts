import {parseSpawnAnchors} from './map-place-labels.ts'

export const quickSearchRegion='chernarus'
export const quickSearchUrl='/maps/data/chernarus-quick-search.json'
export type QuickSearchPoint={x:number;z:number;category:string;label:string;detail?:string;displayLabel?:string;eventGroup?:string}
export type QuickSearchKind='area'|'water'|'fuel'|'water-infra'|'event'
export type QuickSearchEntry={id:string;kind:QuickSearchKind;title:string;aliases:string[];point:QuickSearchPoint}
type QuickSearchMetadata={schema:'dayz-ce-quick-search-v1';region:'chernarus';revision:string;sourceHashes:{points:string;anchors:string}}
export type QuickSearchIndex=QuickSearchMetadata&{entries:QuickSearchEntry[]}
type QuickWireEntry={kind:QuickSearchKind;point:QuickSearchPoint;anchor?:{id:string;name:string}}
export type QuickSearchWire=QuickSearchMetadata&{entries:QuickWireEntry[]}
export type QuickSearchHit=QuickSearchEntry&{distance:number;rank:number}
const world=15360
const revision='7d5a0298ed1382d36e1d95c86f4b88b981961a5f'
const expectedCounts:Record<QuickSearchKind,number>={area:17,water:79,fuel:19,'water-infra':76,event:83}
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
const normalize=(value:string)=>value.normalize('NFKC').toLocaleLowerCase('ru-RU').replaceAll('ё','е').trim().replace(/\s+/gu,' ')
const services:Record<'water'|'fuel'|'water-infra',string[]>={
 water:['вода','колонка','водяная колонка','water','well','pump'],
 fuel:['топливо','заправка','АЗС','fuel','gas station'],
 'water-infra':['вода','водная инфраструктура','water infrastructure'],
}
const extraAreaAliases:Record<string,string[]>={ 'ce:Solnechny':['Solnichniy','Solnichny','Solnechny'] }
function pointKey(point:QuickSearchPoint){return [point.category,point.eventGroup??point.detail??point.label,point.x,point.z].join(':')}
function assertHash(value:unknown):value is string{return typeof value==='string'&&/^[a-f0-9]{64}$/.test(value)}
function isPoint(p:unknown):p is QuickSearchPoint{
 if(!p||typeof p!=='object')return false
 const value=p as QuickSearchPoint
 return Number.isFinite(value.x)&&value.x>=0&&value.x<=world&&Number.isFinite(value.z)&&value.z>=0&&value.z<=world&&typeof value.label==='string'&&value.label.length>0&&value.label.length<=180&&typeof value.category==='string'&&['detail','displayLabel','eventGroup'].every(key=>{const v=value[key as 'detail'|'displayLabel'|'eventGroup'];return v===undefined||typeof v==='string'&&v.length<=200})
}
/** Only the existing exact CE-derived points/medoids, no new coordinates. */
export function buildQuickSearchIndex(pointsData:{revision:string;points:QuickSearchPoint[]},anchorData:unknown,sourceHashes:QuickSearchIndex['sourceHashes']):QuickSearchWire{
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
/** Fail closed on wrong region or undesired source/category; never silently present infrastructure as wells. */
export function parseQuickSearchIndex(raw:unknown,region:string):QuickSearchIndex{
 const data=raw as QuickSearchWire|null
 if(!data||data.schema!=='dayz-ce-quick-search-v1'||data.region!==quickSearchRegion||data.region!==region||data.revision!==revision||!assertHash(data.sourceHashes?.points)||!assertHash(data.sourceHashes?.anchors)||!Array.isArray(data.entries)||data.entries.length!==274)throw new Error('Invalid quick-search index')
 const ids=new Set<string>(),keys=new Set<string>(),counts={...expectedCounts}
 const entries:QuickSearchEntry[]=[]
 for(const entry of data.entries){
  if(!entry||!groups.includes(entry.kind)||!isPoint(entry.point))throw new Error('Invalid quick-search entry')
  const {kind,point,anchor}=entry
  if(kind==='area'&&(!anchor||typeof anchor.id!=='string'||!anchor.id.startsWith('ce:')||anchor.id.length>100||typeof anchor.name!=='string'||!anchor.name||anchor.name.length>100||!['fresh','hop','travel'].includes(point.category)||!point.detail?.endsWith('группа CE: '+anchor.id.slice(3)))||kind==='event'&&(point.category!=='events'||!point.eventGroup||!point.displayLabel)||!['area','event'].includes(kind)&&point.category!==kind)throw new Error('Wrong quick-search category')
  if(kind!=='area'&&anchor!==undefined)throw new Error('Unexpected spawn anchor')
  const id=kind==='area'?anchor!.id:pointKey(point)
  const title=kind==='area'?anchor!.name:point.displayLabel??point.label
  const aliases=kind==='area'?[anchor!.name,anchor!.id.slice(3),...(extraAreaAliases[anchor!.id]??[])]:kind==='event'?[]:services[kind]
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
/** A stale in-flight response is never returned even if the request ignores abort. */
export function createQuickSearchLoader(fetcher:typeof fetch=fetch){
 let epoch=0,controller:AbortController|undefined,pending:Promise<QuickSearchIndex|null>|undefined,cached:QuickSearchIndex|undefined
 function reset(){epoch++;controller?.abort();controller=undefined;pending=undefined}
 function load(region:string):Promise<QuickSearchIndex|null>{
  if(region!==quickSearchRegion){reset();return Promise.resolve(null)}
  if(cached)return Promise.resolve(cached)
  if(pending)return pending
  const requestId=++epoch
  controller=new AbortController()
  const signal=controller.signal
  const promise=(async()=>{
   try{
    const response=await fetcher(quickSearchUrl,{signal})
    if(!response.ok)throw new Error('Quick search unavailable')
    const result=parseQuickSearchIndex(await response.json(),region)
    if(requestId!==epoch||signal.aborted)return null
    cached=result
    return result
   }catch(error){if(requestId!==epoch||signal.aborted)return null;throw error}
  })()
  pending=promise
  void promise.then(()=>{if(pending===promise)pending=undefined},()=>{if(pending===promise)pending=undefined})
  return promise
 }
 return {load,reset}
}
