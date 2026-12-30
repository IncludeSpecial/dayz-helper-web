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
