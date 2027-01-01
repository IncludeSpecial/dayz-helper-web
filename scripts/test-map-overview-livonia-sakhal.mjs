import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {execFileSync} from 'node:child_process'
import assert from 'node:assert/strict'
import test from 'node:test'
import {parseRegionalOverview,categoriesCoveredByOverview,overviewUrl,LI_OVERVIEW_CATEGORY_COUNTS,LI_OVERVIEW_SOURCE_SHA256,SA_OVERVIEW_CATEGORY_COUNTS,SA_OVERVIEW_SOURCE_SHA256} from '../utils/map-overview.ts'
const base=new URL('../public/maps/data/',import.meta.url)

for(const [region,counts,sha,expectedCount,maxRaw] of [['livonia',LI_OVERVIEW_CATEGORY_COUNTS,LI_OVERVIEW_SOURCE_SHA256,354,45000],['sakhal',SA_OVERVIEW_CATEGORY_COUNTS,SA_OVERVIEW_SOURCE_SHA256,158,25000]]) {
 const sourceBytes=readFileSync(new URL(region+'.json',base)),source=JSON.parse(sourceBytes)
 const bytes=readFileSync(new URL(region+'-overview-v1.json',base)),data=JSON.parse(bytes)
 test(region+' basic overview binds exact original records and preserves all category and tier metadata',()=>{
  const parsed=parseRegionalOverview(data,region)
  const expected=source.points.flatMap((p,sourceIndex)=>Object.hasOwn(counts,p.category)?[{sourceIndex,...p}]:[])
  assert.equal(sha,createHash('sha256').update(sourceBytes).digest('hex'))
  assert.equal(parsed.pointCount,source.points.length)
  assert.deepEqual(parsed.categories,source.categories)
  assert.deepEqual(parsed.tierOverlay,source.tierOverlay)
  assert.deepEqual(parsed.points,expected)
  assert.equal(parsed.points.length,expectedCount)
  assert.ok(bytes.length<maxRaw)
  for(const [id,n] of Object.entries(counts))assert.equal(parsed.points.filter(p=>p.category===id).length,n)
 })
 test(region+' coverage and routing never marks uncovered categories as complete',()=>{
  assert.equal(overviewUrl(region),'/maps/data/'+region+'-overview-v1.json')
  assert.ok(categoriesCoveredByOverview([],region))
  assert.ok(categoriesCoveredByOverview(Object.keys(counts),region))
  for(const id of ['water-infra','industrial','events','unknown'])assert.equal(categoriesCoveredByOverview([id],region),false)
  for(const id of ['water','contamination'])assert.equal(categoriesCoveredByOverview([id],region),region==='livonia')
 })
 test(region+' rejects cross-region, stale, forged/incomplete counts, malformed points and tier metadata',()=>{
  for(const other of ['chernarus','nasdara','livonia','sakhal'].filter(r=>r!==region))assert.throws(()=>parseRegionalOverview(data,other))
  for(const mutate of [v=>v.pointDataSha256='0'.repeat(64),v=>v.revision='other',v=>v.pointCount--,v=>v.worldSize++,v=>v.coveredCategories.push('events'),v=>v.coveredCategories[0]='water-infra',v=>v.categories[0].count--,v=>v.categories[0].color='invalid',v=>v.points.pop(),v=>v.points[1].sourceIndex=v.points[0].sourceIndex,v=>v.points[0].sourceIndex=-1,v=>v.points[0].x=v.worldSize+1,v=>v.points[0].category='water-infra',v=>v.points[0].radius=-1,v=>v.tierOverlay.url='/maps/data/chernarus-tiers.webp']){
   const copy=structuredClone(data);mutate(copy);assert.throws(()=>parseRegionalOverview(copy,region))
  }
 })
}

test('Livonia and Sakhal overview files are generated deterministically; CH/NA remain byte-identical',()=>{
 for(const script of ['scripts/build-overview.mjs','scripts/build-overview-nasdara.mjs','scripts/build-overview-livonia-sakhal.mjs'])execFileSync(process.execPath,[script,'--check'],{cwd:new URL('../',import.meta.url)})
})
