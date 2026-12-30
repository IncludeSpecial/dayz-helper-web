import { createHash } from 'node:crypto'
import { mkdir, readFile, readdir, rename, rm, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { gunzipSync } from 'node:zlib'

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..')
const source=path.join(root,'data/vegetation-packs')
const output=path.join(root,'public/maps/vegetation')
const schema='dayz-ce-vegetation-v1'
const sizes={chernarus:15360,livonia:12800,sakhal:15360,nasdara:16384}
const sha256=x=>createHash('sha256').update(x).digest('hex')
const json=x=>Buffer.from(JSON.stringify(x)+'\n')
const indexRaw=await readFile(path.join(source,'index.json'))
const index=JSON.parse(indexRaw)
if(index.schema!==schema||index.revision!=='7d5a0298ed1382d36e1d95c86f4b88b981961a5f'||index.precision!==0.1||index.license!=='ADPL-SA')throw Error('Invalid vegetation index')
const payloads=new Map()
const regions={}
for(const [region,size] of Object.entries(sizes)){
  const packed=await readFile(path.join(source,region+'.json.gz'))
  if(sha256(packed)!==index.packSha256[region])throw Error('Vegetation source hash mismatch: '+region)
  const p=JSON.parse(gunzipSync(packed))
  if(p.schema!==schema||p.region!==region||p.revision!==index.revision||p.precision!==0.1||p.worldSize!==size||p.cellSize!==2048)throw Error('Invalid vegetation pack')
  const cells={};let count=0;const kinds=[0,0,0,0,0]
  const grid=v=>Math.min(Math.floor(v/20480),Math.ceil(size/2048)-1)
  for(const [key,points] of Object.entries(p.shards)){
    if(!/^\d+:\d+$/.test(key)||!Array.isArray(points)||!points.length)throw Error('Invalid vegetation cell')
    const [x,z]=key.split(':').map(Number)
    if(x>=Math.ceil(size/2048)||z>=Math.ceil(size/2048))throw Error('Invalid vegetation cell bounds')
    for(const point of points){
      if(!Array.isArray(point)||point.length!==3||!point.every(Number.isSafeInteger)||point[0]<0||point[1]<0||
         point[0]>size*10||point[1]>size*10||grid(point[0])!==x||grid(point[1])!==z||point[2]<0||point[2]>4)throw Error('Vegetation point out of cell or invalid kind')
      kinds[point[2]]++; count++
    }
    const filename=region+'/x'+x+'/z'+z+'.json'
    const bytes=json({schema,revision:index.revision,region,cellX:x,cellZ:z,precision:0.1,points})
    payloads.set(filename,bytes); cells[key]={url:'/maps/vegetation/'+filename,count:points.length,sha256:sha256(bytes)}
  }
  if(count!==p.count||JSON.stringify(kinds)!==JSON.stringify(p.kindCounts))throw Error('Vegetation count mismatch')
  regions[region]={worldSize:size,cellSize:2048,count,kindCounts:kinds,cells,sourceFiles:p.sourceFiles}
}
const fingerprint=sha256(Buffer.concat([indexRaw,await readFile(fileURLToPath(import.meta.url))]))
payloads.set('manifest.json',json({schema,revision:index.revision,precision:0.1,license:index.license,source:index.source,noticeUrl:'/maps/VEGETATION-NOTICE.txt',fingerprint,regions}))
let valid=true
for(const [name,bytes] of payloads){
  try{if(!(await readFile(path.join(output,name))).equals(bytes)){valid=false;break}}catch{valid=false;break}
}
if(valid){
  async function files(dir){const out=[];for(const item of await readdir(dir,{withFileTypes:true})){const p=path.join(dir,item.name);if(item.isDirectory())out.push(...await files(p));else out.push(path.relative(output,p))}return out}
  const current=await files(output)
  valid=current.length===payloads.size&&current.every(n=>payloads.has(n))
}
if(valid){console.log('Verified vegetation shards: '+(payloads.size-1));process.exit(0)}
const stage=output+'.stage-'+process.pid
const backup=output+'.backup-'+process.pid
try{
  await mkdir(stage,{recursive:true})
  for(const [name,bytes] of payloads){
    const file=path.join(stage,name)
    await mkdir(path.dirname(file),{recursive:true});await writeFile(file,bytes)
  }
  try{await rename(output,backup)}catch(e){if(e.code!=='ENOENT')throw e}
  try{await rename(stage,output)}catch(e){try{await rename(backup,output)}catch{}throw e}
  await rm(backup,{recursive:true,force:true})
  console.log('Generated vegetation shards: '+(payloads.size-1))
} finally {await rm(stage,{recursive:true,force:true})}
