import {readFileSync,writeFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {OVERVIEW_SCHEMA,CH_OVERVIEW_CATEGORIES,CH_OVERVIEW_WORLD_SIZE,parseChernarusOverview} from '../utils/map-overview.ts'

const source=new URL('../public/maps/data/chernarus.json',import.meta.url),dest=new URL('../public/maps/data/chernarus-overview-v1.json',import.meta.url)
const bytes=readFileSync(source),data=JSON.parse(bytes)
const hash=createHash('sha256').update(bytes).digest('hex')
const points=data.points.flatMap((p,sourceIndex)=>CH_OVERVIEW_CATEGORIES.includes(p.category)?[{sourceIndex,...p}]:[])
const result=parseChernarusOverview({schema:OVERVIEW_SCHEMA,region:'chernarus',revision:data.revision,pointDataSha256:hash,pointCount:data.points.length,worldSize:CH_OVERVIEW_WORLD_SIZE,coveredCategories:CH_OVERVIEW_CATEGORIES,categories:data.categories,tierOverlay:data.tierOverlay,points})
const output=JSON.stringify(result)+'\n'
if(process.argv.includes('--check')){if(output!==readFileSync(dest,'utf8'))throw new Error('Overview stale: regenerate after verifying source revision/hash/counts')}
else writeFileSync(dest,output)
console.log(`${points.length} exact basic points, ${Buffer.byteLength(output)} raw bytes`)
