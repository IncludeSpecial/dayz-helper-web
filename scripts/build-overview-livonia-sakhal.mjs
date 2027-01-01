import {readFileSync,writeFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {OVERVIEW_SCHEMA,LI_OVERVIEW_CATEGORY_COUNTS,LI_OVERVIEW_WORLD_SIZE,SA_OVERVIEW_CATEGORY_COUNTS,SA_OVERVIEW_WORLD_SIZE,parseRegionalOverview} from '../utils/map-overview.ts'

for(const [region,counts,worldSize] of [['livonia',LI_OVERVIEW_CATEGORY_COUNTS,LI_OVERVIEW_WORLD_SIZE],['sakhal',SA_OVERVIEW_CATEGORY_COUNTS,SA_OVERVIEW_WORLD_SIZE]]) {
 const source=new URL('../public/maps/data/'+region+'.json',import.meta.url),dest=new URL('../public/maps/data/'+region+'-overview-v1.json',import.meta.url)
 const bytes=readFileSync(source),data=JSON.parse(bytes)
 const hash=createHash('sha256').update(bytes).digest('hex')
 const coveredCategories=Object.keys(counts)
 const points=data.points.flatMap((p,sourceIndex)=>coveredCategories.includes(p.category)?[{sourceIndex,...p}]:[])
 const result=parseRegionalOverview({schema:OVERVIEW_SCHEMA,region,revision:data.revision,pointDataSha256:hash,pointCount:data.points.length,worldSize,coveredCategories,categories:data.categories,tierOverlay:data.tierOverlay,points},region)
 const output=JSON.stringify(result)+'\n'
 if(process.argv.includes('--check')){if(output!==readFileSync(dest,'utf8'))throw new Error(region+' overview stale: regenerate after verifying source revision/hash/counts')}
 else writeFileSync(dest,output)
 console.log(region,points.length+' exact basic points, '+Buffer.byteLength(output)+' raw bytes')
}
