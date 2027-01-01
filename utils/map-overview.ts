import type { VectorCategory, VectorPoint } from './vector-shards'

/** Complete, exact regional points for the existing basic map categories.
 * These are not a full point index and must never be used for compatibility. */
export const OVERVIEW_SCHEMA = 'dayz-ce-overview-v1' as const
export const CH_OVERVIEW_URL = '/maps/data/chernarus-overview-v1.json'
export const CH_OVERVIEW_REVISION = '7d5a0298ed1382d36e1d95c86f4b88b981961a5f'
export const CH_OVERVIEW_SOURCE_SHA256 = 'a82692b410a7373bf93a88aeb9ee39a1c37b388a7f5bb59e6eb5115bda5d37a3'
export const CH_OVERVIEW_POINT_COUNT = 22535
export const CH_OVERVIEW_WORLD_SIZE = 15360
export const CH_OVERVIEW_CATEGORY_COUNTS = {water:79,medic:38,police:56,firefighter:21,contamination:9,fuel:19,landmark:60} as const
export const CH_OVERVIEW_CATEGORIES = Object.keys(CH_OVERVIEW_CATEGORY_COUNTS)
export const NA_OVERVIEW_URL = '/maps/data/nasdara-overview-v1.json'
export const NA_OVERVIEW_SOURCE_SHA256 = 'c61e32e8633ce2f2bcacdfdfeb3500139149942fa6eda19b4b236c7bddbdc7b9'
export const NA_OVERVIEW_POINT_COUNT = 26717
export const NA_OVERVIEW_WORLD_SIZE = 16384
// Only the categories present in the official regional point file. No
// implication about objects outside that file or live resource availability.
export const NA_OVERVIEW_CATEGORY_COUNTS = {medic:177,police:264,firefighter:11,fuel:29,landmark:41} as const
export const LI_OVERVIEW_URL = '/maps/data/livonia-overview-v1.json'
export const LI_OVERVIEW_SOURCE_SHA256 = 'e77a366a41352203ae720c5610c12882ae9874c9fba6664046a8c5b94a1685a0'
export const LI_OVERVIEW_POINT_COUNT = 13250
export const LI_OVERVIEW_WORLD_SIZE = 12800
export const LI_OVERVIEW_CATEGORY_COUNTS = {water:35,medic:128,police:130,firefighter:9,contamination:8,fuel:9,landmark:35} as const
export const SA_OVERVIEW_URL = '/maps/data/sakhal-overview-v1.json'
export const SA_OVERVIEW_SOURCE_SHA256 = 'f52d2214ed42704fff2f9f80a9bdcfb3d7f7f5d1d96dde0b1dcdbd1a6d654ce1'
export const SA_OVERVIEW_POINT_COUNT = 14588
export const SA_OVERVIEW_WORLD_SIZE = 15360
// Sakhal has no water-pump or generic contamination category in this index.
// This says nothing about the live game or other water infrastructure.
export const SA_OVERVIEW_CATEGORY_COUNTS = {medic:69,police:26,firefighter:30,fuel:10,landmark:23} as const
const overviewSpecs = {
 chernarus:{url:CH_OVERVIEW_URL,revision:CH_OVERVIEW_REVISION,sha256:CH_OVERVIEW_SOURCE_SHA256,count:CH_OVERVIEW_POINT_COUNT,size:CH_OVERVIEW_WORLD_SIZE,counts:CH_OVERVIEW_CATEGORY_COUNTS as Readonly<Record<string,number>>},
 nasdara:{url:NA_OVERVIEW_URL,revision:CH_OVERVIEW_REVISION,sha256:NA_OVERVIEW_SOURCE_SHA256,count:NA_OVERVIEW_POINT_COUNT,size:NA_OVERVIEW_WORLD_SIZE,counts:NA_OVERVIEW_CATEGORY_COUNTS as Readonly<Record<string,number>>},
 livonia:{url:LI_OVERVIEW_URL,revision:CH_OVERVIEW_REVISION,sha256:LI_OVERVIEW_SOURCE_SHA256,count:LI_OVERVIEW_POINT_COUNT,size:LI_OVERVIEW_WORLD_SIZE,counts:LI_OVERVIEW_CATEGORY_COUNTS as Readonly<Record<string,number>>},
 sakhal:{url:SA_OVERVIEW_URL,revision:CH_OVERVIEW_REVISION,sha256:SA_OVERVIEW_SOURCE_SHA256,count:SA_OVERVIEW_POINT_COUNT,size:SA_OVERVIEW_WORLD_SIZE,counts:SA_OVERVIEW_CATEGORY_COUNTS as Readonly<Record<string,number>>},
} as const
export type OverviewRegion = keyof typeof overviewSpecs
export function isOverviewRegion(region:string):region is OverviewRegion {return Object.hasOwn(overviewSpecs,region)}
export const overviewUrl = (region:string) => isOverviewRegion(region)?overviewSpecs[region].url:undefined
export type OverviewTier = {url:string;legend:{label:string;color:string}[]}
export type RegionalOverview<R extends OverviewRegion = OverviewRegion> = {
 schema: typeof OVERVIEW_SCHEMA;region:R;revision:string;pointDataSha256:string;pointCount:number;worldSize:number
 coveredCategories:string[];categories:VectorCategory[];tierOverlay:OverviewTier;points:VectorPoint[]
}
export type ChernarusOverview = RegionalOverview<'chernarus'>
export type NasdaraOverview = RegionalOverview<'nasdara'>
export const categoriesCoveredByOverview = (ids:readonly string[],region:string='chernarus') => isOverviewRegion(region)&&ids.every(id=>Object.hasOwn(overviewSpecs[region].counts,id))

export function parseRegionalOverview<R extends OverviewRegion>(raw:unknown,region:R):RegionalOverview<R> {
 const d=raw as RegionalOverview<R>|null
 const spec=overviewSpecs[region], covered=Object.keys(spec.counts)
 if(!d||d.schema!==OVERVIEW_SCHEMA||d.region!==region||d.revision!==spec.revision||d.pointDataSha256!==spec.sha256||d.pointCount!==spec.count||d.worldSize!==spec.size)throw new Error('Overview source mismatch')
 if(!Array.isArray(d.coveredCategories)||d.coveredCategories.length!==covered.length||new Set(d.coveredCategories).size!==covered.length||!categoriesCoveredByOverview(d.coveredCategories,region))throw new Error('Overview coverage mismatch')
 if(!Array.isArray(d.categories)||!d.categories.length||d.categories.length>100)throw new Error('Malformed overview category metadata')
 const counts=new Map<string,number>()
 for(const c of d.categories){
  if(!c||typeof c.id!=='string'||! /^(?:[a-z][a-z-]{0,40})$/.test(c.id)||counts.has(c.id)||typeof c.label!=='string'||!c.label||typeof c.color!=='string'||!/^#[0-9a-f]{6}$/i.test(c.color)||!Number.isInteger(c.count)||c.count<0)throw new Error('Malformed overview category metadata')
  counts.set(c.id,c.count)
 }
 if([...counts.values()].reduce((a,b)=>a+b,0)!==spec.count||Object.entries(spec.counts).some(([id,count])=>counts.get(id)!==count))throw new Error('Overview totals mismatch')
 const tier=d.tierOverlay
 if(!tier||tier.url!=='/maps/data/'+region+'-tiers.webp'||!Array.isArray(tier.legend)||!tier.legend.length||tier.legend.length>8||!tier.legend.every(l=>l&&typeof l.label==='string'&&l.label&&typeof l.color==='string'&&/^#[0-9a-f]{6}$/i.test(l.color)))throw new Error('Invalid overview tier metadata')
 const count=Object.values(spec.counts).reduce<number>((a,b)=>a+b,0)
 if(!Array.isArray(d.points)||d.points.length!==count)throw new Error('Overview point count mismatch')
 let previous=-1
 const coveredCounts=new Map<string,number>()
 for(const p of d.points){
  if(!p||!Number.isInteger(p.sourceIndex)||p.sourceIndex<=previous||p.sourceIndex>=d.pointCount||!categoriesCoveredByOverview([p.category],region)||!Number.isFinite(p.x)||p.x<0||p.x>d.worldSize||!Number.isFinite(p.z)||p.z<0||p.z>d.worldSize||typeof p.label!=='string'||(p.detail!==undefined&&typeof p.detail!=='string')||(p.displayLabel!==undefined&&typeof p.displayLabel!=='string')||p.eventGroup!==undefined||(p.radius!==undefined&&(!Number.isFinite(p.radius)||p.radius<0||p.radius>d.worldSize)))throw new Error('Invalid overview point')
  previous=p.sourceIndex
  coveredCounts.set(p.category,(coveredCounts.get(p.category)??0)+1)
 }
 if(Object.entries(spec.counts).some(([id,n])=>coveredCounts.get(id)!==n))throw new Error('Overview category point count mismatch')
 return d
}

export const parseChernarusOverview = (raw:unknown):ChernarusOverview => parseRegionalOverview(raw,'chernarus')
export const parseNasdaraOverview = (raw:unknown):NasdaraOverview => parseRegionalOverview(raw,'nasdara')
