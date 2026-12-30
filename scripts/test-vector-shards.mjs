import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readFile } from 'node:fs/promises'
import { createHash } from 'node:crypto'
import ts from 'typescript'
import { shardDataset, SCHEMA } from './build-vector-shards.mjs'

// Compile the typed helper for the tests without requiring experimental TS
// execution in Node 20; the application compiles it through Nuxt.
const source=await readFile(new URL('../utils/vector-shards.ts',import.meta.url),'utf8')
const compiled=ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2022}}).outputText
const { parseVectorRegion,viewportShardCells,createVectorViewportLoader,parseVectorShard,pointIntersectsViewport }
  =await import('data:text/javascript;base64,'+Buffer.from(compiled).toString('base64'))

function fixture(){
 return {revision:'synthetic-fixture',categories:[{id:'p',label:'point',color:'#123456',count:3},{id:'r',label:'radius',color:'#abcdef',count:1}],
   points:[
    {x:100,z:100,category:'p',label:'southwest'},
    {x:2048,z:2048,category:'p',label:'corner'},
    {x:4096,z:4096,category:'p',label:'far-edge'},
    {x:2000,z:1000,category:'r',label:'cross-cell radius',radius:100}
   ]}
}
const fullHash='a'.repeat(64)
const make=()=>shardDataset('chernarus',4096,fixture(),{pointDataSha256:fullHash})
const makeManifest=descriptor=>({schema:SCHEMA,fingerprint:'b'.repeat(64),coordinateSpace:'dayz-world-meters-southwest',cellSize:2048,regions:{chernarus:descriptor}})

test('stable source indices, edge and radius coverage, manifest paths',()=>{
 const {descriptor,shards}=make()
 assert.equal(descriptor.pointCount,4)
 assert.equal(shards.size,4)
 assert.equal(descriptor.pointDataSha256,fullHash)
 const east=JSON.parse(shards.get('chernarus/x1/z0.json'))
 assert(east.points.some(p=>p.sourceIndex===3),'radius spans east shard')
 assert(east.points.some(p=>p.sourceIndex===1),'inclusive bounds keep corner')
 const all=new Set()
 for(const raw of shards.values())for(const p of JSON.parse(raw).points){
   const {sourceIndex,...original}=p
   assert.deepEqual(original,fixture().points[sourceIndex])
   all.add(sourceIndex)
 }
 assert.equal(all.size,4)
 assert.equal(parseVectorRegion(makeManifest(descriptor),'chernarus',4096),descriptor)
 assert.equal(parseVectorRegion(makeManifest(descriptor),'chernarus',8000),null)
 const viewport={west:2050,south:900,east:2090,north:1100}
 assert.deepEqual(viewportShardCells(descriptor,viewport).map(c=>c.x+':'+c.z),['1:0'])
 assert.deepEqual(viewportShardCells(descriptor,{west:5000,south:0,east:6000,north:900}),[])
})
test('reject invalid source geometry, unknown category and count mismatch',()=>{
 for(const bad of [{x:-1},{x:NaN},{radius:-1},{category:'bad'},{label:''}]){
  const f=fixture();Object.assign(f.points[0],bad)
  assert.throws(()=>shardDataset('chernarus',4096,f))
 }
 const f=fixture();f.categories[0].count=9
 assert.throws(()=>shardDataset('chernarus',4096,f),/count mismatch/)
})
test('viewport loader deduplicates, filters, caches and rejects stale/corrupt shards',async()=>{
 const {descriptor,shards}=make()
 let calls=0
 const fetchImpl=async url=>{
  calls++
  const file=String(url).split('?')[0].replace('/maps/vector/','')
  return new Response(shards.get(file),{status:200})
 }
 const loader=createVectorViewportLoader({fetchImpl,maxCachedCells:4,concurrency:2})
 const viewport={west:0,south:0,east:4096,north:4096}
 const all=await loader.load(descriptor,viewport)
 assert.deepEqual(all.points.map(p=>p.sourceIndex),[0,1,2,3])
 assert.equal(all.requests,4)
 const warm=await loader.load(descriptor,viewport,{categories:new Set(['r'])})
 assert.deepEqual(warm.points.map(p=>p.sourceIndex),[3])
 assert.equal(warm.requests,0)
 assert.equal(calls,4)
 const clipped=await loader.load(descriptor,{west:2050,south:900,east:2090,north:1100})
 assert.deepEqual(clipped.points.map(p=>p.sourceIndex),[3])
 const key=Object.keys(descriptor.cells)[0],cell=descriptor.cells[key]
 const raw=JSON.parse(shards.get(cell.url.replace('/maps/vector/','')))
 assert.throws(()=>parseVectorShard({...raw,pointDataSha256:'c'.repeat(64)},descriptor,cell),/revision/)
 const ctrl=new AbortController();ctrl.abort()
 await assert.rejects(loader.load(descriptor,viewport,{signal:ctrl.signal}),{name:'AbortError'})
 const limited=createVectorViewportLoader({fetchImpl,maxCachedCells:1})
 await limited.load(descriptor,viewport)
 assert.equal(limited.cacheSize(),1)
})
test('real local CE viewport shards exactly match original source and compatibility hash',async()=>{
 const root=new URL('../public/maps/',import.meta.url)
 const worlds={chernarus:15360,livonia:12800,sakhal:15360,nasdara:16384}
 for(const [region,size] of Object.entries(worlds)){
  const raw=await readFile(new URL('data/'+region+'.json',root))
  const original=JSON.parse(raw)
  const {descriptor,shards}=shardDataset(region,size,original,{pointDataSha256:createHash('sha256').update(raw).digest('hex')})
  const loader=createVectorViewportLoader({fetchImpl:async url=>new Response(shards.get(String(url).split('?')[0].replace('/maps/vector/','')),{status:200})})
  const all=await loader.load(descriptor,{west:0,south:0,east:size,north:size})
  assert.equal(all.points.length,original.points.length)
  for(const p of all.points){const {sourceIndex,...rest}=p;assert.deepEqual(rest,original.points[sourceIndex])}
  for(const [west,south] of [[1000,1000],[size*.4,size*.4],[size-1800,size-1800]]){
   const viewport={west,south,east:west+900,north:south+700}
   const exact=original.points.map((p,sourceIndex)=>({...p,sourceIndex})).filter(p=>pointIntersectsViewport(p,viewport))
   const sharded=await loader.load(descriptor,viewport)
   assert.deepEqual(sharded.points,exact)
  }
 }
})
