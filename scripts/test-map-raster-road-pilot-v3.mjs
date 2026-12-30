import assert from 'node:assert/strict'
import {test} from 'node:test'
import {readFile} from 'node:fs/promises'
import {createHash} from 'node:crypto'
import ts from 'typescript'
const source=await readFile(new URL('../utils/map-raster-road-pilot.ts',import.meta.url),'utf8')
const compiled=ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2022}}).outputText
const {parseRasterRoadPilotV2,parseRasterRoadPilotV3}=await import('data:text/javascript;base64,'+Buffer.from(compiled).toString('base64'))
const bytes=await readFile(new URL('../public/maps/data/natural/chernarus-raster-road-pilot-v2.geojson',import.meta.url))
const v2=JSON.parse(bytes)
const v3=JSON.parse(await readFile(new URL('../public/maps/data/natural/chernarus-raster-road-pilot-v3.geojson',import.meta.url),'utf8'))
test('v3 independent raster bands preserve v2 exactly and project native source pixels',()=>{
  assert.equal(createHash('sha256').update(bytes).digest('hex'),'582dbbb1bea2a4ea0e18fd418106cb59b090d79430e5783d59ecc8c302ef0ff8')
  const parsed=parseRasterRoadPilotV3(v3)
  assert.equal(parsed.length,77);assert.equal(parsed.reduce((n,x)=>n+x.length,0),2443)
  assert.deepEqual(v3.features.slice(0,36),v2.features)
  assert.deepEqual(parsed,v3.features.map(f=>f.geometry.coordinates))
  assert.deepEqual(parsed.slice(0,36),parseRasterRoadPilotV2(v2))
  assert.throws(()=>parseRasterRoadPilotV3(v2));assert.throws(()=>parseRasterRoadPilotV2(v3))
})
test('v3 rejects malformed metadata, new contrast profile, duplicated and displaced pixels, invalid prefix',()=>{
  const edit=fn=>{const a=structuredClone(v3);fn(a);return a}
  for(const item of [
    edit(a=>a.metadata.baselineV2Sha256='bad'),edit(a=>a.metadata.waterMaskSha256.sea='bad'),
    edit(a=>a.metadata.dimInlandThresholds.sideContrastMin=1),edit(a=>a.metadata.reviewedStrips['central-road-west'].contrastProfile='standard'),
    edit(a=>a.metadata.reviewedStrips['west-edge-coast'].scanAxis='row'),edit(a=>a.features.pop()),
    edit(a=>a.features[40].geometry.coordinates[0][0]+=.01),edit(a=>a.features[40].properties.sourcePixels[0][0]+=.1),
    edit(a=>a.features[40].properties.sourcePixels[1]=a.features[40].properties.sourcePixels[0]),edit(a=>a.features[40].properties.approximate=false),
    edit(a=>a.features[40].properties.sourcePixels[0]=[0,0]),edit(a=>a.features[0].geometry.coordinates[0][0]+=.01)
  ])assert.throws(()=>parseRasterRoadPilotV3(item))
})
