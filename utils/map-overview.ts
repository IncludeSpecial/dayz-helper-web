import type { VectorCategory, VectorPoint } from './vector-shards'

/** Complete, exact Chernarus points for the seven existing basic map categories.
 * These are not a full point index and must never be used for compatibility. */
export const OVERVIEW_SCHEMA = 'dayz-ce-overview-v1' as const
export const CH_OVERVIEW_URL = '/maps/data/chernarus-overview-v1.json'
export const CH_OVERVIEW_REVISION = '7d5a0298ed1382d36e1d95c86f4b88b981961a5f'
export const CH_OVERVIEW_SOURCE_SHA256 = 'a82692b410a7373bf93a88aeb9ee39a1c37b388a7f5bb59e6eb5115bda5d37a3'
export const CH_OVERVIEW_POINT_COUNT = 22535
export const CH_OVERVIEW_WORLD_SIZE = 15360
export const CH_OVERVIEW_CATEGORY_COUNTS = {water:79,medic:38,police:56,firefighter:21,contamination:9,fuel:19,landmark:60} as const
export const CH_OVERVIEW_CATEGORIES = Object.keys(CH_OVERVIEW_CATEGORY_COUNTS)
export type OverviewTier = {url:string;legend:{label:string;color:string}[]}
export type ChernarusOverview = {
 schema: typeof OVERVIEW_SCHEMA;region:'chernarus';revision:string;pointDataSha256:string;pointCount:number;worldSize:number
 coveredCategories:string[];categories:VectorCategory[];tierOverlay:OverviewTier;points:VectorPoint[]
}
export const categoriesCoveredByOverview = (ids:readonly string[]) => ids.every(id=>Object.hasOwn(CH_OVERVIEW_CATEGORY_COUNTS,id))

export function parseChernarusOverview(raw:unknown):ChernarusOverview {
 const d=raw as ChernarusOverview|null
 if(!d||d.schema!==OVERVIEW_SCHEMA||d.region!=='chernarus'||d.revision!==CH_OVERVIEW_REVISION||d.pointDataSha256!==CH_OVERVIEW_SOURCE_SHA256||d.pointCount!==CH_OVERVIEW_POINT_COUNT||d.worldSize!==CH_OVERVIEW_WORLD_SIZE)throw new Error('Overview source mismatch')
 if(!Array.isArray(d.coveredCategories)||d.coveredCategories.length!==CH_OVERVIEW_CATEGORIES.length||new Set(d.coveredCategories).size!==CH_OVERVIEW_CATEGORIES.length||!categoriesCoveredByOverview(d.coveredCategories))throw new Error('Overview coverage mismatch')
 if(!Array.isArray(d.categories)||!d.categories.length||d.categories.length>100)throw new Error('Malformed overview category metadata')
 const counts=new Map<string,number>()
 for(const c of d.categories){
  if(!c||typeof c.id!=='string'||! /^(?:[a-z][a-z-]{0,40})$/.test(c.id)||counts.has(c.id)||typeof c.label!=='string'||!c.label||typeof c.color!=='string'||!/^#[0-9a-f]{6}$/i.test(c.color)||!Number.isInteger(c.count)||c.count<0)throw new Error('Malformed overview category metadata')
  counts.set(c.id,c.count)
 }
 if([...counts.values()].reduce((a,b)=>a+b,0)!==CH_OVERVIEW_POINT_COUNT||Object.entries(CH_OVERVIEW_CATEGORY_COUNTS).some(([id,count])=>counts.get(id)!==count))throw new Error('Overview totals mismatch')
 const tier=d.tierOverlay
 if(!tier||tier.url!=='/maps/data/chernarus-tiers.webp'||!Array.isArray(tier.legend)||!tier.legend.length||tier.legend.length>8||!tier.legend.every(l=>l&&typeof l.label==='string'&&l.label&&typeof l.color==='string'&&/^#[0-9a-f]{6}$/i.test(l.color)))throw new Error('Invalid overview tier metadata')
 const count=Object.values(CH_OVERVIEW_CATEGORY_COUNTS).reduce<number>((a,b)=>a+b,0)
 if(!Array.isArray(d.points)||d.points.length!==count)throw new Error('Overview point count mismatch')
 let previous=-1
 const coveredCounts=new Map<string,number>()
 for(const p of d.points){
  if(!p||!Number.isInteger(p.sourceIndex)||p.sourceIndex<=previous||p.sourceIndex>=d.pointCount||!categoriesCoveredByOverview([p.category])||!Number.isFinite(p.x)||p.x<0||p.x>d.worldSize||!Number.isFinite(p.z)||p.z<0||p.z>d.worldSize||typeof p.label!=='string'||(p.detail!==undefined&&typeof p.detail!=='string')||(p.displayLabel!==undefined&&typeof p.displayLabel!=='string')||p.eventGroup!==undefined||(p.radius!==undefined&&(!Number.isFinite(p.radius)||p.radius<0||p.radius>d.worldSize)))throw new Error('Invalid overview point')
  previous=p.sourceIndex
  coveredCounts.set(p.category,(coveredCounts.get(p.category)??0)+1)
 }
 if(Object.entries(CH_OVERVIEW_CATEGORY_COUNTS).some(([id,n])=>coveredCounts.get(id)!==n))throw new Error('Overview category point count mismatch')
 return d
}
