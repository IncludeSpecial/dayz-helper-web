import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readFile } from 'node:fs/promises'
import ts from 'typescript'
const source=await readFile(new URL('../utils/map-clusters.ts', import.meta.url),'utf8')
const compiled=ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2022}}).outputText
const {parseClusterManifest,parseClusterSummary,parseClusterDetails,visibleClusterKeys}=await import('data:text/javascript;base64,'+Buffer.from(compiled).toString('base64'))
const counts={vegetation:50,fruit:5,path:2,rail:1}
const make=()=>({revision:'fixture',schema:'dayz-ce-clusters-v1',regions:{chernarus:{worldSize:4096,cellSize:2048,summaryUrl:'/maps/clusters/chernarus/summary.json',counts,cells:{'0:0':{url:'/maps/clusters/chernarus/x0/z0.json',count:3},'1:1':{url:'/maps/clusters/chernarus/x1/z1.json',count:4}}}}})
test('validate manifest and select only visible cells',()=>{
 const region=parseClusterManifest(make(),[{id:'chernarus',size:4096}]).regions.chernarus
 assert.deepEqual(visibleClusterKeys(region,{minX:100,maxX:800,minZ:200,maxZ:1000}),['0:0'])
 assert.deepEqual(visibleClusterKeys(region,{minX:2100,maxX:4096,minZ:2100,maxZ:4096}),['1:1'])
 assert.deepEqual(visibleClusterKeys(region,{minX:4200,maxX:5100,minZ:200,maxZ:1000}),[])
 const bad=make();bad.regions.chernarus.cells['1:1'].url='https://invalid.example/path'
 assert.throws(()=>parseClusterManifest(bad,[{id:'chernarus',size:4096}]))
})
test('summary requires aligned coordinates and source revision',()=>{
 const valid={revision:'fixture',region:'chernarus',gridSize:256,cells:[{x:256,z:0,...counts}]}
 assert.equal(parseClusterSummary(valid,'fixture','chernarus',4096).cells.length,1)
 assert.throws(()=>parseClusterSummary({...valid,revision:'wrong'},'fixture','chernarus',4096))
 assert.throws(()=>parseClusterSummary({...valid,cells:[{x:257,z:0,...counts}]},'fixture','chernarus',4096))
})
test('detail rejects out-of-cell points and unrecognized categories; supports exact world edge',()=>{
 const valid={revision:'fixture',region:'chernarus',cellX:1,cellZ:1,points:[{x:4096,z:4096,kind:'rail',name:'test'}],vegetation:[{x:2048,z:2048,count:2}]}
 assert.equal(parseClusterDetails(valid,'fixture','chernarus',4096,1,1).points.length,1)
 assert.throws(()=>parseClusterDetails({...valid,points:[{x:2047,z:4096,kind:'rail',name:'wrong'}]},'fixture','chernarus',4096,1,1))
 assert.throws(()=>parseClusterDetails({...valid,points:[{x:4096,z:4096,kind:'road',name:'wrong'}]},'fixture','chernarus',4096,1,1))
})
test('only explicit verified path segments accepted, no invented geometry',()=>{
 const valid={revision:'fixture',region:'chernarus',cellX:1,cellZ:1,points:[{x:3000,z:3000,kind:'path',name:'test',segment:[[2980,3000],[3020,3000]]}],vegetation:[]}
 assert.deepEqual(parseClusterDetails(valid,'fixture','chernarus',4096,1,1).points[0].segment,[[2980,3000],[3020,3000]])
 assert.throws(()=>parseClusterDetails({...valid,points:[{...valid.points[0],kind:'rail'}]},'fixture','chernarus',4096,1,1))
 assert.throws(()=>parseClusterDetails({...valid,points:[{...valid.points[0],segment:[[0,0],[10000,3000]]}]},'fixture','chernarus',4096,1,1))
})
test('curved road footprint accepts only bounded closed single-model exterior, keeps old data',()=>{
 const footprint=[[[3000,3000],[3010,3002],[3012,3010],[3002,3010],[3000,3000]]]
 const point={x:3000,z:3000,kind:'path',name:'curve',footprint}
 const valid={revision:'fixture',region:'chernarus',cellX:1,cellZ:1,points:[point],vegetation:[]}
 const parse=points=>parseClusterDetails({...valid,points},'fixture','chernarus',4096,1,1)
 assert.deepEqual(parse([point]).points[0].footprint,footprint)
 assert.equal(parse([{...point,footprint:undefined}]).points[0].name,'curve')
 assert.throws(()=>parse([{...point,kind:'fruit'}]))
 assert.throws(()=>parse([{...point,segment:[[3000,3000],[3010,3000]]}]))
 assert.throws(()=>parse([{...point,footprint:[footprint[0].slice(0,-1)]}]))
 assert.throws(()=>parse([{...point,footprint:[[[3000,3000],[3090,3000],[3010,3010],[3000,3000]]]}]))
 assert.throws(()=>parse([{...point,footprint:[[[3000,3000],[3010,3000],[3020,3000],[3000,3000]]]}]))
})
test('straight footprint is a bounded closed rectangle and may coexist only with a valid path segment',()=>{
 const rectangle=[[10,20],[20,20],[20,24],[10,24],[10,20]]
 const base={revision:'fixture',region:'chernarus',cellX:0,cellZ:0,vegetation:[]}
 const point={x:15,z:22,kind:'path',name:'source',segment:[[10,22],[20,22]],straightFootprint:rectangle}
 const parse=p=>parseClusterDetails({...base,points:[p]},'fixture','chernarus',4096,0,0).points[0]
 assert.deepEqual(parse(point).straightFootprint,rectangle)
 for(const bad of [{...point,kind:'rail'},{...point,segment:undefined},{...point,segment:[[10,22],[10,22]]},{...point,straightFootprint:[[10,20],[20,24],[20,20],[10,24],[10,20]]},{...point,straightFootprint:[[10,20],[20,20],[20,24],[11,24],[10,20]]},{...point,straightFootprint:[[10,20],[200,20],[200,24],[10,24],[10,20]]},{...point,straightFootprint:rectangle.slice(0,4)}]) assert.throws(()=>parse(bad))
})
test('all generated straight model rings parse without geometry loss',async()=>{
 const {gunzipSync}=await import('node:zlib')
 const expectedPinned={livonia:7868,sakhal:1299,nasdara:7777}
 let total=0
 for (const region of ['chernarus','livonia','sakhal','nasdara']) {
  const pack=JSON.parse(gunzipSync(await readFile(new URL('../data/cluster-packs/'+region+'.json.gz',import.meta.url))))
  assert.equal(pack.revision,'7d5a0298ed1382d36e1d95c86f4b88b981961a5f','Update the pinned integration expectations when refreshing CE')
  assert.ok(Number.isInteger(pack.metadata.straightFootprintCount),`Missing straight footprints count in ${region}`)
  let count=0
  for (const [key,shard] of Object.entries(pack.shards)) {
   const [x,z]=key.split(':').map(Number)
   const result=parseClusterDetails(shard,pack.revision,region,pack.metadata.worldSize,x,z)
   count+=result.points.filter(p=>p.straightFootprint).length
  }
  assert.equal(count,pack.metadata.straightFootprintCount)
  if (region in expectedPinned) assert.equal(count,expectedPinned[region],`Pinned ${region} geometry lost`)
  if(region!=='chernarus') total+=count
 }
 // Legacy compatibility is covered by the fixture above, not by accepting
 // an empty committed release pack. Chernarus may gain licensed geometry.
 assert.equal(total,16944)
})
test('Chernarus CE sample axis accepts only a centred bounded path/rail pair',()=>{
 const base={revision:'fixture',region:'chernarus',cellX:1,cellZ:1,points:[],vegetation:[]}
 const point={x:3000,z:3000,kind:'rail',name:'Rail1',sampleAxis:[[2998,3000],[3002,3000]]}
 const parse=points=>parseClusterDetails({...base,points},'fixture','chernarus',4096,1,1)
 assert.deepEqual(parse([point]).points[0].sampleAxis,point.sampleAxis)
 assert.throws(()=>parse([{...point,sampleAxis:[[2998,3000],[3001,3000]]}]))
 assert.throws(()=>parse([{...point,kind:'fruit'}]))
 assert.throws(()=>parse([{...point,sampleAxis:[[2950,3000],[3050,3000]]}]))
 assert.throws(()=>parse([{...point,samples:[[2998,3000],[3000,3000],[3002,3000]]}]))
 assert.throws(()=>parseClusterDetails({...base,region:'livonia',points:[point]},'fixture','livonia',4096,1,1))
})
