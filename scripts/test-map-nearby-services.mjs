import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {findNearestQuickServices,findQuickSearchHits,parseQuickSearchIndex,mapBearingDegrees} from '../utils/map-quick-search.ts'

const load=region=>parseQuickSearchIndex(JSON.parse(readFileSync(new URL('../public/maps/data/'+region+'-quick-search.json',import.meta.url))),region)

test('nearest configured services are independently selected from the exact named CE anchor, not map center',()=>{
 const index=load('chernarus')
 for(const center of [{x:13575,z:6480},{x:0,z:0},{x:15360,z:15360}]){
  const area=findQuickSearchHits(index,'Солнечный',center)[0].hits[0]
  assert.deepEqual([area.point.x,area.point.z],[13481.7,6116.1])
  const services=findNearestQuickServices(index,area)
  assert.deepEqual(services.map(s=>[s.kind,s.point.x,s.point.z,Math.round(s.distance),mapBearingDegrees(area.point,s.point)]),[['water',13391.9,6276.5,184,331],['fuel',13369.9,6611.6,508,347]])
  for(const s of services)assert.equal(s.distance,Math.min(...index.entries.filter(entry=>entry.kind===s.kind).map(entry=>Math.hypot(entry.point.x-area.point.x,entry.point.z-area.point.z))))
 }
 const area=findQuickSearchHits(index,'Солнечный',{x:13575,z:6480})[0].hits[0]
 const infrastructure=index.entries.filter(e=>e.kind==='water-infra').sort((a,b)=>Math.hypot(a.point.x-area.point.x,a.point.z-area.point.z)-Math.hypot(b.point.x-area.point.x,b.point.z-area.point.z))[0]
 assert.deepEqual([infrastructure.point.x,infrastructure.point.z],[13295,6242.3])
 assert.ok(findNearestQuickServices(index,area).every(s=>s.id!==infrastructure.id))
})

test('Livonia named group works; forged, cross-region and unsupported anchors fail closed',()=>{
 const index=load('livonia')
 const area=findQuickSearchHits(index,'Тополин',{x:2174,z:7461})[0].hits[0]
 assert.deepEqual(findNearestQuickServices(index,area).map(s=>[s.kind,s.point.x,s.point.z,Math.round(s.distance),mapBearingDegrees(area.point,s.point)]),[['water',1958.6,7020.8,490,206],['fuel',2014.8,7364.9,186,239]])
 const ch=load('chernarus')
 assert.deepEqual(findNearestQuickServices(ch,area),[])
 assert.deepEqual(findNearestQuickServices(index,{...area,point:{...area.point,x:area.point.x+1}}),[])
 assert.deepEqual(findNearestQuickServices(index,index.entries.find(e=>e.kind==='water')),[])
 for(const region of ['sakhal','nasdara'])assert.deepEqual(findNearestQuickServices(load(region),area),[])
})

test('deterministic ties and absent pump do not substitute non-potable water infrastructure',()=>{
 const index=load('chernarus'), area=index.entries.find(e=>e.kind==='area')
 const pump=index.entries.find(e=>e.kind==='water'), fuel=index.entries.find(e=>e.kind==='fuel')
 const infra=index.entries.find(e=>e.kind==='water-infra')
 const mk=(service,id,dx)=>({...service,id,point:{...service.point,x:area.point.x+dx,z:area.point.z}})
 const fixture={...index,entries:[area,mk(pump,'b',10),mk(pump,'a',-10),mk(fuel,'fuel',20),mk(infra,'infra',1)]}
 assert.deepEqual(findNearestQuickServices(fixture,area).map(s=>s.id),['a','fuel'])
 const withoutWater={...fixture,entries:fixture.entries.filter(e=>e.kind!=='water')}
 assert.deepEqual(findNearestQuickServices(withoutWater,area).map(s=>s.id),['fuel'])
})

test('map bearing uses northeast X/Z orientation; no direction at coincident or non-finite points',()=>{
 const origin={x:100,z:250}
 for(const [dx,dz,bearing] of [[0,1,0],[1,1,45],[1,0,90],[1,-1,135],[0,-1,180],[-1,-1,225],[-1,0,270],[-1,1,315],[-.001,1,0],[-.01,1,359]]){
  assert.equal(mapBearingDegrees(origin,{x:origin.x+dx,z:origin.z+dz}),bearing)
 }
 assert.equal(mapBearingDegrees(origin,origin),null)
 assert.equal(mapBearingDegrees(origin,{x:Infinity,z:250}),null)
})
