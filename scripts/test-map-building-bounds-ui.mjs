import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readFile } from 'node:fs/promises'
import ts from 'typescript'
const source=await readFile(new URL('../utils/map-building-bounds.ts',import.meta.url),'utf8')
const compiled=ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2022}}).outputText
const {parseBuildingBounds}=await import('data:text/javascript;base64,'+Buffer.from(compiled).toString('base64'))
const feature=(ring,properties={className:'test',sourceDate:'04/09/19 11:13:12',approximate:true})=>({type:'Feature',geometry:{type:'Polygon',coordinates:[ring]},properties})
const collection=(feature)=>({type:'FeatureCollection',features:[feature]})
test('historical rotated rectangle accepted; non-approximate, invalid date, crossed, out-of-world bounds rejected',()=>{
 const valid=feature([[10,10],[19,19],[15,23],[6,14],[10,10]])
 assert.equal(parseBuildingBounds(collection(valid),100).length,1)
 for(const bad of [{...valid,properties:{...valid.properties,approximate:false}},{...valid,properties:{...valid.properties,sourceDate:'2026'}} ,feature([[0,0],[20,20],[20,0],[0,20],[0,0]]),feature([[95,20],[105,20],[105,30],[95,30],[95,20]])]) assert.throws(()=>parseBuildingBounds(collection(bad),100))
})
