import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { gunzipSync } from 'node:zlib'
import { Buffer } from 'node:buffer'
import ts from 'typescript'

const url=code=>'data:text/javascript;base64,'+Buffer.from(code).toString('base64')
const compile=async path=>ts.transpileModule(await readFile(new URL('../utils/'+path,import.meta.url),'utf8'),{compilerOptions:{module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2022}}).outputText
const clusterUrl=url(await compile('map-clusters.ts'))
const {parseClusterDetails}=await import(clusterUrl)
const {tileWorldBounds,tileClusterKeys,renderClusterTile,ClusterTileShardCache}=await import(url((await compile('cartographic-tiles.ts')).replace("'./map-clusters'",JSON.stringify(clusterUrl))))
const fixture={worldSize:5000,cellSize:2048,cells:Object.fromEntries(Array.from({length:3},(_,x)=>Array.from({length:3},(_,z)=>[x+':'+z,{count:1,url:''}])).flat())}
const blank={points:[],vegetation:[]}
test('CRS.Simple signed y and partial edges',()=>{
 assert.deepEqual(tileWorldBounds({x:1,y:-2,z:0}),{minX:256,maxX:512,minZ:256,maxZ:512})
 assert.deepEqual(tileWorldBounds({x:2,y:-3,z:1}),{minX:256,maxX:384,minZ:256,maxZ:384})
 assert.deepEqual(tileClusterKeys(fixture,{x:8,y:-9,z:0}),['0:0','0:1','1:0','1:1'])
 assert.deepEqual(tileClusterKeys(fixture,{x:20,y:-1,z:0}),[])
 assert.deepEqual(tileClusterKeys(fixture,{x:0,y:0,z:0}),[])
})
function fake() {
 const calls=[]
 const ctx=new Proxy({}, {get:(_,key)=>(...args)=>calls.push([key,...args]),set:(_,key,value)=>{calls.push([key,value]);return true}})
 return {ctx,calls}
}
test('retina transform, verified world geometry and clip on a partial east edge',()=>{
 const {ctx,calls}=fake()
 renderClusterTile(ctx,{x:19,y:-2,z:0},[{vegetation:[],points:[
  {kind:'path',x:4885,z:300,footprint:[[[4885,300],[4900,300],[4900,310],[4885,300]]]},
  {kind:'path',x:4902,z:310,segment:[[4902,310],[4920,330]]},
  {kind:'rail',x:4905,z:340}, {kind:'fruit',x:100,z:100}
 ]}],['path','rail','fruit'],{worldSize:5000,dpr:2})
 assert.deepEqual(calls.find(c=>c[0]==='setTransform'),['setTransform',2,0,0,2,0,0])
 assert.deepEqual(calls.find(c=>c[0]==='rect'),['rect',0,0,136,256])
 assert.deepEqual(calls.filter(c=>c[0]==='moveTo'),[['moveTo',21,212],['moveTo',38,202]])
 assert.equal(calls.filter(c=>c[0]==='arc').length,1)
 assert.equal(calls.filter(c=>c[0]==='closePath').length,1)
 assert.deepEqual(calls.at(-1),['restore'])
})
const awaitablePack=await readFile(new URL('../data/cluster-packs/livonia.json.gz',import.meta.url))
test('actual licensed source path footprint/segment produces original CSS coordinates',()=>{
 const pack=JSON.parse(gunzipSync(Buffer.from(awaitablePack)))
 const key=Object.keys(pack.shards).find(k=>pack.shards[k].points.some(p=>p.footprint))
 const raw=pack.shards[key], [x,z]=key.split(':').map(Number)
 const data=parseClusterDetails(raw,pack.revision,pack.region,pack.metadata.worldSize,x,z)
 const point=data.points.find(p=>p.footprint)
 assert.ok(point)
 const coords={x:Math.floor(point.x/256),y:Math.floor(-point.z/256),z:0}
 const {ctx,calls}=fake()
 renderClusterTile(ctx,coords,[{points:[point],vegetation:[]}],['path'],{worldSize:pack.metadata.worldSize})
 const bounds=tileWorldBounds(coords)
 const [a,b]=point.footprint[0]
 assert.deepEqual(calls.find(c=>c[0]==='moveTo'),['moveTo',a[0]-bounds.minX,bounds.maxZ-a[1]])
 assert.deepEqual(calls.find(c=>c[0]==='lineTo'),['lineTo',b[0]-bounds.minX,bounds.maxZ-b[1]])
})
const tick=()=>new Promise(r=>setImmediate(r))
test('shared loads, bounded concurrency and last-consumer cancellation',async()=>{
 const jobs=[]
 const cache=new ClusterTileShardCache((key,signal)=>new Promise((resolve,reject)=>{
  jobs.push({key,signal,resolve})
  signal.addEventListener('abort',()=>reject(signal.reason),{once:true})
 }),2,1)
 const abort=new AbortController(), second=new AbortController()
 const p=cache.get('a',abort.signal), q=cache.get('a',second.signal), queued=cache.get('b')
 const cancelled=assert.rejects(p,{name:'AbortError'})
 await tick(); assert.equal(jobs.length,1)
 abort.abort(); await cancelled; assert.equal(jobs[0].signal.aborted,false)
 jobs[0].resolve(blank); assert.equal(await q,blank); await tick()
 assert.equal(jobs.length,2); jobs[1].resolve(blank); await queued; await tick()
 const third=new AbortController(), pending=cache.get('c',third.signal), cancelled2=assert.rejects(pending,{name:'AbortError'})
 await tick(); third.abort(); await cancelled2; assert.equal(jobs[2].signal.aborted,true)
})
test('LRU eviction, region clear prevents stale completion and retries',async()=>{
 let count=0
 const cache=new ClusterTileShardCache(async()=>{count++;return blank},2,2)
 await cache.get('a'); await cache.get('b'); await cache.get('a'); await cache.get('c'); await cache.get('a')
 assert.equal(count,3); await cache.get('b'); assert.equal(count,4)
 let finish
 const delayed=new ClusterTileShardCache(()=>new Promise(r=>{finish=r}))
 const old=delayed.get('region-old')
 await tick(); const failed=assert.rejects(old,{name:'AbortError'}); delayed.clear(); await failed
 finish(blank); await tick()
 const next=delayed.get('region-old'); await tick(); finish(blank); assert.equal(await next,blank)
})
test('exact vegetation positions replace aggregate cells only when supplied',()=>{
 const {ctx,calls}=fake()
 renderClusterTile(ctx,{x:1,y:-2,z:0},[{points:[],vegetation:[{x:256,z:256,count:9}]}],['vegetation'],{worldSize:5000,vegetationPoints:[{x:270.1,z:300.2}]})
 assert.equal(calls.filter(c=>c[0]==='fillRect').length,0)
 const arc=calls.find(c=>c[0]==='arc')
 assert.ok(Math.abs(arc[1]-14.1)<1e-8 && Math.abs(arc[2]-211.8)<1e-8)
})
test('actual straight footprint is filled instead of duplicating its fallback line',()=>{
 const {ctx,calls}=fake()
 renderClusterTile(ctx,{x:1,y:-2,z:0},[{vegetation:[],points:[{
   kind:'path',x:270,z:300,segment:[[260,300],[280,300]],straightFootprint:[[260,298],[280,298],[280,302],[260,302],[260,298]]
 }]}],['path'],{worldSize:5000})
 assert.equal(calls.filter(c=>c[0]==='moveTo').length,1)
 assert.equal(calls.filter(c=>c[0]==='closePath').length,1)
 assert.equal(calls.filter(c=>c[0]==='fill').length,1)
 assert.equal(calls.filter(c=>c[0]==='stroke').length,1)
})
test('generic point-array shard cache retains identity and type-independent values',async()=>{
 const points=[{x:1,z:2}]
 const cache=new ClusterTileShardCache(async()=>points)
 assert.equal(await cache.get('tile'),points)
 assert.equal(await cache.get('tile'),points)
})
test('actual Chernarus CE sample axis draws one independent dashed schematic segment',async()=>{
 const pack=JSON.parse(gunzipSync(await readFile(new URL('../data/cluster-packs/chernarus.json.gz',import.meta.url))))
 const key=Object.keys(pack.shards).find(k=>pack.shards[k].points.some(p=>p.sampleAxis))
 const [x,z]=key.split(':').map(Number)
 const data=parseClusterDetails(pack.shards[key],pack.revision,pack.region,pack.metadata.worldSize,x,z)
 const point=data.points.find(p=>p.sampleAxis)
 assert.ok(point)
 const coords={x:Math.floor(point.x/256),y:Math.floor(-point.z/256),z:0}
 const {ctx,calls}=fake()
 renderClusterTile(ctx,coords,[{points:[point],vegetation:[]}],[point.kind],{worldSize:pack.metadata.worldSize,compactPoints:true,dpr:2})
 assert.equal(calls.filter(c=>c[0]==='moveTo').length,1)
 assert.equal(calls.filter(c=>c[0]==='lineTo').length,1)
 const box=tileWorldBounds(coords)
 const [a,b]=point.sampleAxis
 assert.deepEqual(calls.find(c=>c[0]==='moveTo'),['moveTo',a[0]-box.minX,box.maxZ-a[1]])
 assert.deepEqual(calls.find(c=>c[0]==='lineTo'),['lineTo',b[0]-box.minX,box.maxZ-b[1]])
 assert.deepEqual(calls.filter(c=>c[0]==='setLineDash'),[['setLineDash',[2,2]],['setLineDash',[]]])
})
