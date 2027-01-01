import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {execFileSync} from 'node:child_process'
import assert from 'node:assert/strict'
import test from 'node:test'
import {parseNasdaraOverview,parseChernarusOverview,categoriesCoveredByOverview,overviewUrl,NA_OVERVIEW_CATEGORY_COUNTS,NA_OVERVIEW_SOURCE_SHA256} from '../utils/map-overview.ts'
const base=new URL('../public/maps/data/',import.meta.url)
const sourceBytes=readFileSync(new URL('nasdara.json',base)),source=JSON.parse(sourceBytes)
const bytes=readFileSync(new URL('nasdara-overview-v1.json',base)),data=JSON.parse(bytes)
test('Nasdara basic overview binds exact original records and preserves all regional category and tier metadata',()=>{
 const parsed=parseNasdaraOverview(data)
 const expected=source.points.flatMap((p,sourceIndex)=>Object.hasOwn(NA_OVERVIEW_CATEGORY_COUNTS,p.category)?[{sourceIndex,...p}]:[])
 assert.equal(NA_OVERVIEW_SOURCE_SHA256,createHash('sha256').update(sourceBytes).digest('hex'))
 assert.equal(parsed.pointCount,source.points.length)
 assert.deepEqual(parsed.categories,source.categories)
 assert.deepEqual(parsed.tierOverlay,source.tierOverlay)
 assert.deepEqual(parsed.points,expected)
 assert.equal(parsed.points.length,522)
 assert.ok(bytes.length<60000)
 for(const [id,n] of Object.entries(NA_OVERVIEW_CATEGORY_COUNTS))assert.equal(parsed.points.filter(p=>p.category===id).length,n)
 execFileSync(process.execPath,['scripts/build-overview-nasdara.mjs','--check'],{cwd:new URL('../',import.meta.url)})
})
test('coverage and routing are regional; only original available basic categories qualify',()=>{
 assert.equal(overviewUrl('nasdara'),'/maps/data/nasdara-overview-v1.json')
 assert.equal(overviewUrl('chernarus'),'/maps/data/chernarus-overview-v1.json')
 assert.equal(overviewUrl('livonia'),'/maps/data/livonia-overview-v1.json');assert.equal(overviewUrl('sakhal'),'/maps/data/sakhal-overview-v1.json');assert.equal(overviewUrl('unknown'),undefined)
 assert.ok(categoriesCoveredByOverview([], 'nasdara'));assert.ok(categoriesCoveredByOverview(Object.keys(NA_OVERVIEW_CATEGORY_COUNTS),'nasdara'))
 for(const id of ['water','contamination','water-infra','industrial','events','unknown'])assert.equal(categoriesCoveredByOverview([id],'nasdara'),false)
 assert.ok(categoriesCoveredByOverview(['water'],'chernarus'))
})
test('reject cross-region, stale, forged/incomplete counts, malformed points and tier metadata',()=>{
 assert.throws(()=>parseChernarusOverview(data))
 assert.throws(()=>parseNasdaraOverview(JSON.parse(readFileSync(new URL('chernarus-overview-v1.json',base)))))
 for(const mutate of [v=>v.pointDataSha256='0'.repeat(64),v=>v.revision='other',v=>v.pointCount--,v=>v.worldSize=15360,v=>v.coveredCategories.push('events'),v=>v.coveredCategories[0]='water',v=>v.categories[0].count--,v=>v.categories[0].color='invalid',v=>v.points.pop(),v=>v.points[1].sourceIndex=v.points[0].sourceIndex,v=>v.points[0].sourceIndex=-1,v=>v.points[0].x=v.worldSize+1,v=>v.points[0].category='water-infra',v=>v.points[0].radius=-1,v=>v.tierOverlay.url='/maps/data/chernarus-tiers.webp']){
  const copy=structuredClone(data);mutate(copy);assert.throws(()=>parseNasdaraOverview(copy))
 }
})
