import assert from 'node:assert/strict'
import {test} from 'node:test'
import {readFile} from 'node:fs/promises'
import ts from 'typescript'
const source=await readFile(new URL('../utils/map-raster-road-pilot.ts',import.meta.url),'utf8')
const compiled=ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2022}}).outputText
const {parseRasterRoadPilot}=await import('data:text/javascript;base64,'+Buffer.from(compiled).toString('base64'))
const raw=JSON.parse(await readFile(new URL('../public/maps/data/natural/chernarus-raster-road-pilot.geojson',import.meta.url),'utf8'))
test('pinned Chernarus independent native raster pixel chains',()=>{
  const parsed=parseRasterRoadPilot(raw)
  assert.equal(parsed.length,8);assert.equal(parsed.reduce((n,x)=>n+x.length,0),486)
  assert.deepEqual(parsed,raw.features.map(f=>f.geometry.coordinates))
})
test('reject forged world position, missing point, wrong region/metadata, joined spans and malformed source pixels',()=>{
  const edit=fn=>{const a=structuredClone(raw);fn(a);return a}
  for(const item of [
    edit(a=>a.metadata.region='livonia'),edit(a=>a.metadata.sourceSha256='bad'),edit(a=>a.features.pop()),
    edit(a=>a.features[0].geometry.coordinates[0][0]+=.01),
    edit(a=>a.features[0].properties.sourcePixels[0][0]+=.1),
    edit(a=>a.features[0].properties.sourcePixels[2]=a.features[0].properties.sourcePixels[1]),
    edit(a=>a.features[0].properties.approximate=false),
    edit(a=>a.features[0].geometry.coordinates.push(...a.features[1].geometry.coordinates))
  ])assert.throws(()=>parseRasterRoadPilot(item))
})
const {parseRasterRoadPilotV2}=await import('data:text/javascript;base64,'+Buffer.from(compiled).toString('base64'))
const v2=JSON.parse(await readFile(new URL('../public/maps/data/natural/chernarus-raster-road-pilot-v2.geojson',import.meta.url),'utf8'))
test('expanded independently reviewed raster stripes preserve existing v1 asset and pixel chain projection',()=>{
  const parsed=parseRasterRoadPilotV2(v2)
  assert.equal(parsed.length,36);assert.equal(parsed.reduce((n,x)=>n+x.length,0),1560)
  assert.deepEqual(v2.features.slice(0,8),raw.features)
  assert.deepEqual(parsed,v2.features.map(f=>f.geometry.coordinates))
  assert.throws(()=>parseRasterRoadPilotV2(raw))
  assert.throws(()=>parseRasterRoadPilot(v2))
})
test('expanded raster guard rejects wrong mask provenance, malformed column scan, duplicated and displaced pixel',()=>{
  const edit=fn=>{const a=structuredClone(v2);fn(a);return a}
  for(const item of [
    edit(a=>a.metadata.waterMaskSha256.fresh='bad'),edit(a=>a.metadata.reviewedStrips['southeast-curve'].scanAxis='row'),
    edit(a=>a.features.pop()),edit(a=>a.features[10].properties.sourcePixels[0][0]+=.01),
    edit(a=>a.features[10].geometry.coordinates[0][0]+=.01),
    edit(a=>a.features[10].properties.sourcePixels[1]=a.features[10].properties.sourcePixels[0]),
    edit(a=>a.features[10].properties.reviewedStrip='east-south'),
    edit(a=>a.features[10].properties.approximate=false)
  ])assert.throws(()=>parseRasterRoadPilotV2(item))
})
