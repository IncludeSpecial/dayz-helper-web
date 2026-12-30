import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readFile } from 'node:fs/promises'
import ts from 'typescript'
const source=await readFile(new URL('../utils/map-water-cells.ts',import.meta.url),'utf8')
const compiled=ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2022}}).outputText
const {parseWaterCells}=await import('data:text/javascript;base64,'+Buffer.from(compiled).toString('base64'))
const raw=JSON.parse(await readFile(new URL('../public/maps/data/natural/chernarus-water-cells.geojson',import.meta.url),'utf8'))
test('pinned real water mask polygon rings and holes, preserve game X/Z',()=>{
  const parsed=parseWaterCells(raw)
  assert.equal(parsed.sea.length,31)
  assert.equal(parsed.fresh.length,502)
  assert.equal(parsed.sea.reduce((n,p)=>n+p.length-1,0),51)
  assert.equal(parsed.fresh.reduce((n,p)=>n+p.length-1,0),20)
  assert.deepEqual(parsed.sea,raw.features.find(f=>f.properties.kind==='sea').geometry.coordinates)
})
test('reject wrong region, schema, malformed non-grid/self-touch/diagonal/outside rings and changed metadata',()=>{
  const edit=(fn)=>{const a=structuredClone(raw);fn(a);return a}
  const ring=a=>a.features[0].geometry.coordinates[0][0]
  for(const a of [
    edit(a=>a.metadata.region='livonia'),edit(a=>a.metadata.schema='unknown'),edit(a=>a.metadata.revision='bad'),
    edit(a=>ring(a)[0][0]=-.5),edit(a=>ring(a)[0][1]=1),edit(a=>ring(a).pop()),
    edit(a=>ring(a)[2]=ring(a)[1]),edit(a=>ring(a)[2]=[ring(a)[2][0]+3.75,ring(a)[2][1]+3.75]),
    edit(a=>a.metadata.layers.sea.maskCells++),edit(a=>a.features.splice(1,1))
  ])assert.throws(()=>parseWaterCells(a))
})
