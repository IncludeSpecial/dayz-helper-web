import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {buildQuickSearchIndex,parseQuickSearchIndex,findQuickSearchHits,createQuickSearchLoader,quickSearchUrl,quickSearchDescription} from '../utils/map-quick-search.ts'

const base=new URL('../public/maps/data/',import.meta.url)
const points=readFileSync(new URL('chernarus.json',base)),anchors=readFileSync(new URL('chernarus-spawn-labels.json',base))
const manifest=readFileSync(new URL('chernarus-quick-search.json',base))
const source=JSON.parse(points),named=JSON.parse(anchors),wire=JSON.parse(manifest)
const index=parseQuickSearchIndex(wire,'chernarus')
const center={x:13575,z:6480}
const find=q=>findQuickSearchHits(index,q,center)
const hash=v=>createHash('sha256').update(v).digest('hex')

test('small index contains every named CE anchor, event and service; no new coordinates',()=>{
 const rebuilt=buildQuickSearchIndex(source,named,{points:hash(points),anchors:hash(anchors)})
 assert.equal(JSON.stringify(rebuilt)+'\n',manifest.toString())
 assert.equal(index.entries.length,274)
 assert.ok(manifest.length<60000)
 assert.ok(manifest.length<points.length/25)
 for(const kind of ['area','water','fuel','water-infra','event']){
  const expected=kind==='area'?named.anchors.map(a=>a.point):source.points.filter(p=>kind==='event'?p.category==='events'&&p.eventGroup&&p.displayLabel:p.category===kind)
  assert.deepEqual(index.entries.filter(e=>e.kind===kind).map(e=>e.point),expected)
 }
})

test('area anchor comes before similarly named events in Russian and alternate transliterations',()=>{
 for(const term of ['Солнечный','Solnechny','Solnichniy']){
  const result=find(term)
  const hit=result[0].hits[0]
  assert.equal(result[0].kind,'area')
  assert.equal(hit.id,'ce:Solnechny')
  assert.deepEqual([hit.point.x,hit.point.z],[13481.7,6116.1])
 }
 const result=find('Солнечный')
 assert.equal(result[1].kind,'event')
 assert.equal(result[1].hits.length,3)
 assert.match(quickSearchDescription.area,/не центр населённого пункта/)
 const raw=find('Train_Accident_Solnichniy')
 assert.equal(raw[0].hits[0].point.eventGroup,'Train_Accident_Solnichniy')
})

test('water and fuel aliases show correct configured facilities, grouping and centre-distance',()=>{
 const water=find('вода')
 assert.deepEqual(water.map(g=>g.kind),['water','water-infra'])
 assert.deepEqual([water[0].hits[0].point.x,water[0].hits[0].point.z,Math.round(water[0].hits[0].distance)],[13391.9,6276.5,274])
 assert.deepEqual([water[1].hits[0].point.x,water[1].hits[0].point.z,Math.round(water[1].hits[0].distance)],[13295,6242.3,367])
 assert.equal(find('колонка')[0].hits[0].id,water[0].hits[0].id)
 for(const term of ['топливо','заправка']){
  const fuel=find(term)
  assert.deepEqual(fuel.map(g=>g.kind),['fuel'])
  assert.deepEqual([fuel[0].hits[0].point.x,fuel[0].hits[0].point.z,Math.round(fuel[0].hits[0].distance)],[13369.9,6611.6,244])
 }
 assert.match(quickSearchDescription['water-infra'],/не питьевой источник/)
 assert.match(quickSearchDescription.water,/не гарантировано/)
 assert.match(quickSearchDescription.fuel,/не гарантировано/)
 assert.equal(find('в').length,0)
 assert.equal(find('неизвестный объект').length,0)
 assert.equal(findQuickSearchHits(index,'вода',{x:593.1,z:5287.2})[0].hits[0].distance,0)
})

test('malformed/cross-region index, duplicate entries and fake categories are rejected',()=>{
 assert.throws(()=>parseQuickSearchIndex(wire,'livonia'))
 assert.throws(()=>parseQuickSearchIndex({...wire,revision:'old'},'chernarus'))
 const malformed=structuredClone(wire)
 malformed.entries[17]=malformed.entries[18]
 assert.throws(()=>parseQuickSearchIndex(malformed,'chernarus'))
 const fake=structuredClone(wire)
 fake.entries.find(e=>e.kind==='water-infra').point.category='water'
 assert.throws(()=>parseQuickSearchIndex(fake,'chernarus'))
 const out=structuredClone(wire)
 out.entries[0].point.x=20000
 assert.throws(()=>parseQuickSearchIndex(out,'chernarus'))
})

test('loader deduplicates concurrent requests, ignores stale response after switch and reuses approved index',async()=>{
 const pending=[]
 const loader=createQuickSearchLoader((url,options)=>new Promise(resolve=>pending.push({url,signal:options.signal,resolve})))
 const old=loader.load('chernarus')
 assert.equal(loader.load('chernarus'),old)
 assert.equal(await loader.load('livonia'),null)
 assert.equal(pending[0].signal.aborted,true)
 const fresh=loader.load('chernarus')
 assert.equal(pending.length,2)
 assert.ok(pending.every(p=>p.url===quickSearchUrl))
 pending[0].resolve({ok:true,json:async()=>wire})
 assert.equal(await old,null)
 pending[1].resolve({ok:true,json:async()=>wire})
 const loaded=await fresh
 assert.equal(loaded.entries.length,274)
 loader.reset()
 assert.equal(await loader.load('chernarus'),loaded)
 assert.equal(pending.length,2)
})

test('loader recovers from malformed index without implicitly fetching full objects',async()=>{
 const requests=[]
 const loader=createQuickSearchLoader(async url=>{
  requests.push(url)
  return {ok:true,json:async()=>requests.length===1?{bad:true}:wire}
 })
 await assert.rejects(loader.load('chernarus'))
 assert.equal((await loader.load('chernarus')).entries.length,274)
 assert.deepEqual(requests,[quickSearchUrl,quickSearchUrl])
})
