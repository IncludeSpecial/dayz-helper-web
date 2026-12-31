import {readFileSync,writeFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {OVERVIEW_SCHEMA,NA_OVERVIEW_CATEGORY_COUNTS,NA_OVERVIEW_WORLD_SIZE,parseNasdaraOverview} from '../utils/map-overview.ts'

const source=new URL('../public/maps/data/nasdara.json',import.meta.url),dest=new URL('../public/maps/data/nasdara-overview-v1.json',import.meta.url)
const bytes=readFileSync(source),data=JSON.parse(bytes)
const hash=createHash('sha256').update(bytes).digest('hex')
const coveredCategories=Object.keys(NA_OVERVIEW_CATEGORY_COUNTS)
const points=data.points.flatMap((p,sourceIndex)=>coveredCategories.includes(p.category)?[{sourceIndex,...p}]:[])
const result=parseNasdaraOverview({schema:OVERVIEW_SCHEMA,region:'nasdara',revision:data.revision,pointDataSha256:hash,pointCount:data.points.length,worldSize:NA_OVERVIEW_WORLD_SIZE,coveredCategories,categories:data.categories,tierOverlay:data.tierOverlay,points})
const output=JSON.stringify(result)+'\n'
if(process.argv.includes('--check')){if(output!==readFileSync(dest,'utf8'))throw new Error('Nasdara overview stale: regenerate after verifying source revision/hash/counts')}
else writeFileSync(dest,output)
console.log(`${points.length} exact basic Nasdara points, ${Buffer.byteLength(output)} raw bytes`)
