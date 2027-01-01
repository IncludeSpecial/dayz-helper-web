import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {buildRegionalQuickSearchIndex,parseQuickSearchIndex,findQuickSearchHits,createQuickSearchLoader,quickSearchAsset,isQuickSearchRegion,quickSearchHasAreas,quickSearchEntryDescription,quickSearchDescription} from '../utils/map-quick-search.ts'
import {namedSpawnAnchors} from '../utils/map-place-labels.ts'
const base=new URL('../public/maps/data/',import.meta.url),regions=['livonia','sakhal','nasdara']
const read=name=>readFileSync(new URL(name+'.json',base)), hash=b=>createHash('sha256').update(b).digest('hex')
const wires=Object.fromEntries(['chernarus',...regions].map(r=>[r,JSON.parse(read(r+'-quick-search'))]))
const indexes=Object.fromEntries(regions.map(r=>[r,parseQuickSearchIndex(wires[r],r)]))
const find=(r,q,x,z)=>findQuickSearchHits(indexes[r],q,{x,z})
const fixture=(r,q,x,z,kind,coords)=>{
 const groups=find(r,q,x,z), hit=groups.find(g=>g.kind===kind).hits[0];assert.deepEqual([hit.point.x,hit.point.z,Math.round(hit.distance)],coords)
}
test('all three regional quick indexes regenerate byte-identically from existing source and do not invent points',()=>{
 for(const r of regions){const bytes=read(r),data=JSON.parse(bytes),wire=wires[r],idx=indexes[r];assert.equal(JSON.stringify(buildRegionalQuickSearchIndex(data,r,hash(bytes)))+'\n',read(r+'-quick-search').toString());assert.equal(wire.sourceHashes.points,hash(bytes));assert.ok(read(r+'-quick-search').length<65000);assert.ok(read(r+'-quick-search').length<bytes.length/15);assert.equal(idx.entries.length,{livonia:227,sakhal:392,nasdara:338}[r]);for(const kind of ['area','water','fuel','water-infra','event']){const expected=kind==='area'?namedSpawnAnchors(data.points).map(a=>a.point):data.points.filter(p=>kind==='event'?p.category==='events':p.category===kind);assert.deepEqual(idx.entries.filter(e=>e.kind===kind).map(e=>e.point),expected)}}
 assert.equal(hash(read('chernarus-quick-search')),'c8571fdd03b841c8985045155b35a4536fe6cb08383809063c3e6e245d000642')
})
test('Livonia source-named area, exact CE services and event type fixtures',()=>{
 for(const q of ['Topolin','Тополин','WestTopolin'])fixture('livonia',q,2174,7461,'area',[2173.9,7460.7,0]);assert.deepEqual(find('livonia','вода',2174,7461).map(g=>g.kind),['water','water-infra']);fixture('livonia','вода',2174,7461,'water',[1958.6,7020.8,490]);fixture('livonia','вода',2174,7461,'water-infra',[1846.5,7174.2,435]);fixture('livonia','заправка',2174,7461,'fuel',[2014.8,7364.9,186]);fixture('livonia','StaticHeliCrash',2174,7461,'event',[2639.9,6405.3,1154]);assert.ok(quickSearchHasAreas('livonia'))
})
test('Sakhal and Nasdara contain no fabricated named spawn anchors or potable pumps; possible event classes retained',()=>{
 for(const r of ['sakhal','nasdara']){assert.equal(quickSearchHasAreas(r),false);assert.equal(find(r,'Тополин',8000,8000).length,0);assert.equal(find(r,'колонка',8000,8000).length,0);assert.deepEqual(find(r,'вода',8000,8000).map(g=>g.kind),r==='nasdara'?['water-infra','event']:['water-infra'])}
 fixture('sakhal','заправка',13915,11778,'fuel',[13914.8,11778.2,0]);fixture('sakhal','вода',13915,11778,'water-infra',[13452.7,12275.2,679]);fixture('nasdara','заправка',13715,12758,'fuel',[13715.2,12757.9,0]);fixture('nasdara','вода',13715,12758,'water-infra',[13186.2,12094.4,849]);fixture('nasdara','StaticWaterTruck',13715,12758,'event',[13731.6,12853.2,97]);assert.equal(find('nasdara','Водовоз',13715,12758)[0].hits[0].point.eventGroup,undefined)
})
test('Nasdara water alias finds only the existing 66 possible truck events and preserves infrastructure separation',()=>{
 const index=indexes.nasdara
 const trucks=index.entries.filter(entry=>entry.kind==='event'&&entry.point.detail==='StaticWaterTruck')
 const eventAliasWater=index.entries.filter(entry=>entry.kind==='event'&&entry.aliases.includes('вода'))
 assert.equal(trucks.length,66)
 assert.deepEqual(eventAliasWater,trucks)
 for(const q of ['вода','Водовоз','StaticWaterTruck']){
  fixture('nasdara',q,8192,8192,'event',[7889.3,8073.4,325])
  const results=find('nasdara',q,8192,8192), event=results.find(g=>g.kind==='event')
  assert.deepEqual(results.map(g=>g.kind),q==='вода'?['water-infra','event']:['event'])
  assert.equal(event.hits.length,5)
  assert.ok(event.hits.every(hit=>hit.point.detail==='StaticWaterTruck'))
  assert.match(quickSearchEntryDescription('nasdara',event.hits[0]),/Возможная позиция водовоза CE, наличие на сервере не гарантировано/)
 }
 assert.equal(findQuickSearchHits(index,'вода',{x:8192,z:8192},100).find(g=>g.kind==='event').hits.length,66)
 for(const region of ['livonia','sakhal','chernarus']){
  const idx=region==='chernarus'?parseQuickSearchIndex(wires.chernarus,region):indexes[region]
  assert.ok(idx.entries.filter(entry=>entry.kind==='event').every(entry=>!entry.aliases.includes('вода')))
  assert.equal(quickSearchEntryDescription(region,trucks[0]),quickSearchDescription.event)
 }
 assert.equal(quickSearchEntryDescription('nasdara',{...trucks[0],point:{...trucks[0].point,detail:'StaticWaterTruckExtra'}}),quickSearchDescription.event)
 assert.equal(quickSearchEntryDescription('nasdara',index.entries.find(e=>e.kind==='water-infra')),quickSearchDescription['water-infra'])
})
test('regional parser rejects wrong region/schema/hash/count, fabricated water/area, duplicate and out-of-world entries',()=>{
 for(const r of regions){const wire=wires[r];assert.throws(()=>parseQuickSearchIndex(wire,'chernarus'));assert.throws(()=>parseQuickSearchIndex({...wire,region:'chernarus'},r));assert.throws(()=>parseQuickSearchIndex({...wire,sourceHashes:{points:'0'.repeat(64)}},r));assert.throws(()=>parseQuickSearchIndex({...wire,entries:wire.entries.slice(1)},r));let bad=structuredClone(wire);bad.entries[1]=bad.entries[0];assert.throws(()=>parseQuickSearchIndex(bad,r));bad=structuredClone(wire);bad.entries[0].point.x={livonia:12801,sakhal:15361,nasdara:16385}[r];assert.throws(()=>parseQuickSearchIndex(bad,r));bad=structuredClone(wire);bad.entries.find(e=>e.kind==='water-infra').point.category='water';assert.throws(()=>parseQuickSearchIndex(bad,r));bad=structuredClone(wire);bad.entries.find(e=>e.kind==='event').point.detail=undefined;assert.throws(()=>parseQuickSearchIndex(bad,r))}
 assert.equal(isQuickSearchRegion('toString'),false)
})
test('loader isolates region cache and ignores aborted/stale replies even when switching to cached region',async()=>{
 const pending=[],loader=createQuickSearchLoader((url,opt)=>new Promise(resolve=>pending.push({url,signal:opt.signal,resolve})))
 const l=loader.load('livonia');assert.equal(l,loader.load('livonia'));assert.equal(pending[0].url,quickSearchAsset('livonia'))
 const s=loader.load('sakhal');assert.equal(pending[0].signal.aborted,true);pending[0].resolve({ok:true,json:async()=>wires.livonia});assert.equal(await l,null)
 pending[1].resolve({ok:true,json:async()=>wires.sakhal});const sc=await s;assert.equal(sc.region,'sakhal')
 const n=loader.load('nasdara');assert.equal(await loader.load('sakhal'),sc);assert.equal(pending[2].signal.aborted,true);pending[2].resolve({ok:true,json:async()=>wires.nasdara});assert.equal(await n,null)
 const fresh=loader.load('livonia');pending[3].resolve({ok:true,json:async()=>wires.sakhal});await assert.rejects(fresh);const retry=loader.load('livonia');pending[4].resolve({ok:true,json:async()=>wires.livonia});const lc=await retry;assert.equal(lc.region,'livonia');loader.reset();assert.equal(await loader.load('livonia'),lc);assert.equal(pending.length,5)
})
