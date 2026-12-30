import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import {roadSegmentIntersectsViewport as hit, visibleRoadChainCount as count} from '../utils/map-road-viewport.ts'

const box={west:0,south:0,east:10,north:10}
test('clips through-crossings and rejects diagonal bbox overlaps',()=>{
 assert.equal(hit([-2,5],[12,5],box),true)
 assert.equal(hit([5,-2],[5,12],box),true)
 assert.equal(hit([-2,9],[1,12],box),false)
 assert.equal(hit([9,-2],[12,1],box),false)
 assert.equal(hit([11,0],[11,10],box),false)
 assert.equal(hit([-2,10],[12,10],box),true)
 assert.equal(hit([-1,-1],[0,0],box),true)
 assert.equal(hit([5,5],[6,6],box),true)
})
test('counts each independent chain once, no invented segments, rejects invalid bounds',()=>{
 assert.equal(count([[[-2,5],[5,5],[12,5]],[[1,1],[9,9]],[[11,11],[12,12]],[[0,0]],[[1,1],[1,1]]],box),2)
 assert.equal(count([[[1,1],[NaN,4],[9,9]]],box),0)
 assert.equal(count([[[1,1],[9,9]]],{...box,east:0}),null)
 assert.equal(count([],{...box,north:Infinity}),null)
 assert.equal(count([],box),0)
})
test('actual archived v2 reviewed chains: mobile viewport coverage and real empty area',async()=>{
 const raw=JSON.parse(await readFile(new URL('../public/maps/data/natural/chernarus-raster-road-pilot-v2.geojson',import.meta.url),'utf8'))
 const chains=raw.features.map(f=>f.geometry.coordinates)
 const window=(x,z,w,h)=>({west:x-w/2,south:z-h/2,east:x+w/2,north:z+h/2})
 for(const [w,h,coast,north] of [[320,434,3,4],[390,578,5,4]]){
  assert.equal(count(chains,window(13575,6480,w,h)),coast)
  assert.equal(count(chains,window(6364,12709,w,h)),north)
  assert.equal(count(chains,window(7680,7680,w,h)),0)
 }
})
