import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {execFileSync} from 'node:child_process'
import assert from 'node:assert/strict'
import test from 'node:test'
import {parseChernarusOverview,categoriesCoveredByOverview,CH_OVERVIEW_CATEGORIES,CH_OVERVIEW_CATEGORY_COUNTS,CH_OVERVIEW_SOURCE_SHA256} from '../utils/map-overview.ts'
const base=new URL('../public/maps/data/',import.meta.url)
const sourceBytes=readFileSync(new URL('chernarus.json',base)),source=JSON.parse(sourceBytes)
const bytes=readFileSync(new URL('chernarus-overview-v1.json',base)),data=JSON.parse(bytes)

test('exact basic overview retains global metadata, all original source indexes/coordinates/radii and source SHA',()=>{
 const parsed=parseChernarusOverview(data)
 const expected=source.points.flatMap((p,sourceIndex)=>CH_OVERVIEW_CATEGORIES.includes(p.category)?[{sourceIndex,...p}]:[])
 assert.equal(CH_OVERVIEW_SOURCE_SHA256,createHash('sha256').update(sourceBytes).digest('hex'))
 assert.equal(parsed.pointCount,source.points.length)
 assert.deepEqual(parsed.categories,source.categories)
 assert.deepEqual(parsed.tierOverlay,source.tierOverlay)
 assert.deepEqual(parsed.points,expected)
 assert.equal(parsed.points.length,282)
 assert.ok(bytes.length<40000)
 for(const [id,n] of Object.entries(CH_OVERVIEW_CATEGORY_COUNTS))assert.equal(parsed.points.filter(p=>p.category===id).length,n)
 execFileSync(process.execPath,['scripts/build-overview.mjs','--check'],{cwd:new URL('../',import.meta.url)})
})
test('overview coverage never promotes omitted categories to complete',()=>{
 assert.ok(categoriesCoveredByOverview([]));assert.ok(categoriesCoveredByOverview(['water','fuel','landmark']));assert.ok(categoriesCoveredByOverview(CH_OVERVIEW_CATEGORIES))
 for(const id of ['military','industrial','water-infra','events','unknown'])assert.equal(categoriesCoveredByOverview(['water',id]),false)
})
test('overview rejects stale/forged metadata, missing count, malformed points or wrong category coverage',()=>{
 for(const mutate of [v=>v.pointDataSha256='0'.repeat(64),v=>v.revision='other',v=>v.pointCount--,v=>v.coveredCategories.push('events'),v=>v.coveredCategories[0]='events',v=>v.categories[0].count--,v=>v.categories[0].color='invalid',v=>v.points.pop(),v=>v.points[1].sourceIndex=v.points[0].sourceIndex,v=>v.points[0].sourceIndex=-1,v=>v.points[0].x=v.worldSize+1,v=>v.points[0].category='events',v=>v.points[0].radius=-1,v=>v.tierOverlay.url='/wrong']){
  const copy=structuredClone(data);mutate(copy);assert.throws(()=>parseChernarusOverview(copy))
 }
})
