import {readFileSync,writeFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {buildQuickSearchIndex,buildRegionalQuickSearchIndex} from '../utils/map-quick-search.ts'

const base=new URL('../public/maps/data/',import.meta.url)
const points=readFileSync(new URL('chernarus.json',base))
const anchors=readFileSync(new URL('chernarus-spawn-labels.json',base))
const hash=bytes=>createHash('sha256').update(bytes).digest('hex')
const index=buildQuickSearchIndex(JSON.parse(points),JSON.parse(anchors),{points:hash(points),anchors:hash(anchors)})
const output=JSON.stringify(index)+'\n'
const dest=new URL('chernarus-quick-search.json',base)
if(process.argv.includes('--check')){
 if(readFileSync(dest,'utf8')!==output)throw new Error('Quick search index stale; regenerate')
}else writeFileSync(dest,output)
console.log(index.entries.length+' quick-search entries, '+Buffer.byteLength(output)+' raw bytes')

for(const region of ['livonia','sakhal','nasdara']){
 const input=readFileSync(new URL(`${region}.json`,base))
 const data=buildRegionalQuickSearchIndex(JSON.parse(input),region,hash(input))
 const output=JSON.stringify(data)+'\n'
 const dest=new URL(`${region}-quick-search.json`,base)
 if(process.argv.includes('--check')){
  if(readFileSync(dest,'utf8')!==output)throw new Error(`${region} quick search index stale; regenerate`)
 }else writeFileSync(dest,output)
 console.log(`${region}: ${data.entries.length} quick-search entries, ${Buffer.byteLength(output)} raw bytes`)
}
