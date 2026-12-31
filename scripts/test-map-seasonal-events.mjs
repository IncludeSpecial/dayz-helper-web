import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import ts from 'typescript'
const source = await readFile(new URL('../utils/map-seasonal-events.ts',import.meta.url),'utf8')
const js = ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2022}}).outputText
const {parseSeasonalPoints,isSeasonalRegion,seasonalDateStatus,isSeasonalBaselineRegion,parseSeasonalBaselineExamples}=await import('data:text/javascript;base64,'+Buffer.from(js).toString('base64'))
const data=JSON.parse(await readFile(new URL('../public/maps/data/seasonal-christmas-2026.json',import.meta.url),'utf8'))

test('checked worlds, exact point counts and original coordinates',()=>{
 for(const [region,tree,sleigh] of [['sakhal',25,38],['nasdara',22,86]]) {
  assert.ok(isSeasonalRegion(region))
  const points=parseSeasonalPoints(data,region)
  assert.equal(points.filter(p=>p.kind==='tree').length,tree)
  assert.equal(points.filter(p=>p.kind==='sleigh').length,sleigh)
  for(const kind of ['tree','sleigh']) assert.deepEqual(points.filter(p=>p.kind===kind).map(({x,z})=>({x,z})),data.regions[region].events[kind].points)
 }
 for(const region of ['chernarus','livonia','__proto__',null]) {
  assert.equal(isSeasonalRegion(region),false)
  assert.throws(()=>parseSeasonalPoints(data,region))
 }
})
test('reject malformed, stale revision, out-of-bounds, duplicate and incomplete data',()=>{
 for(const mutate of [d=>{d.schema='other'},d=>{d.sourceRevision='old'},d=>{d.announcedEndDate='2028-01-11'},d=>{d.regions.sakhal.worldSize=12800},d=>{d.regions.sakhal.events.tree.eventId='wrong'},d=>{d.regions.sakhal.events.tree.positionMode='fixed'},d=>{d.regions.sakhal.events.tree.points.pop()},d=>{d.regions.sakhal.events.tree.points[0].x=-1},d=>{d.regions.sakhal.events.tree.points[0].z=Infinity},d=>{d.regions.sakhal.events.tree.points[0].x='123'},d=>{d.regions.sakhal.events.tree.points[1]={...d.regions.sakhal.events.tree.points[0]}}]) {
  const copy=structuredClone(data); mutate(copy); assert.throws(()=>parseSeasonalPoints(copy,'sakhal'))
 }
})
test('calendar-only announcement status (not a server event availability check)',()=>{
 assert.equal(seasonalDateStatus(new Date('2026-12-13T23:59:59Z')),'upcoming')
 assert.equal(seasonalDateStatus(new Date('2026-12-14T00:00:00Z')),'announced')
 assert.equal(seasonalDateStatus(new Date('2027-01-11T23:59:59Z')),'announced')
 assert.equal(seasonalDateStatus(new Date('2027-01-12T00:00:00Z')),'archive')
})

test('standard mission example pack preserves distinct provenance, point counts and original coordinates',async()=>{
 const baseline=JSON.parse(await readFile(new URL('../public/maps/data/seasonal-christmas-2026-baseline.json',import.meta.url),'utf8'))
 for(const [region,tree,sleigh] of [['chernarus',13,21],['livonia',17,22]]){
  assert.ok(isSeasonalBaselineRegion(region));assert.equal(isSeasonalRegion(region),false)
  const points=parseSeasonalBaselineExamples(baseline,region)
  assert.equal(points.filter(p=>p.kind==='tree').length,tree)
  assert.equal(points.filter(p=>p.kind==='sleigh').length,sleigh)
  for(const kind of ['tree','sleigh']) assert.deepEqual(points.filter(p=>p.kind===kind).map(({x,z})=>({x,z})),baseline.regions[region].events[kind].points)
  assert.throws(()=>parseSeasonalPoints(baseline,region))
  assert.throws(()=>parseSeasonalBaselineExamples(data,region))
 }
 for(const region of ['sakhal','nasdara','__proto__',null]){
  assert.equal(isSeasonalBaselineRegion(region),false)
  assert.throws(()=>parseSeasonalBaselineExamples(baseline,region))
 }
 for(const mutate of [d=>{d.schema=data.schema},d=>{d.provenance='explicit-seasonal'},d=>{d.regions.livonia.events.sleigh.rawCount=22},d=>{d.regions.livonia.events.sleigh.points[0].x=12801},d=>{d.regions.chernarus.events.tree.points[0].z=-1},d=>{d.regions.chernarus.events.tree.points[1]={...d.regions.chernarus.events.tree.points[0]}},d=>{d.regions.chernarus.events.tree.points.pop()}]){
  const copy=structuredClone(baseline);mutate(copy);assert.throws(()=>parseSeasonalBaselineExamples(copy,mutate.toString().includes('livonia')?'livonia':'chernarus'))
 }
})
