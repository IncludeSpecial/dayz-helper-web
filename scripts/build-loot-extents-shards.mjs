import {createHash} from 'node:crypto'
import {mkdir,readFile,rename,rm,writeFile} from 'node:fs/promises'
import path from 'node:path'
import {gunzipSync} from 'node:zlib'
const root=path.resolve(import.meta.dirname,'..'),source=path.join(root,'data/loot-extents-packs'),output=path.join(root,'public/maps/loot-extents')
const schema='dayz-ce-loot-extents-v1',revision='7d5a0298ed1382d36e1d95c86f4b88b981961a5f',region='chernarus',worldSize=15360,cellSize=2048
const sha=b=>createHash('sha256').update(b).digest('hex'),json=v=>Buffer.from(JSON.stringify(v)+'\n')
const index=JSON.parse(await readFile(path.join(source,'index.json'))),packed=await readFile(path.join(source,'chernarus.json.gz'))
if(index.schema!==schema||index.revision!==revision||index.license!=='ADPL-SA'||sha(packed)!==index.sha256)throw Error('Loot extents source hash mismatch')
const pack=JSON.parse(gunzipSync(packed))
if(pack.schema!==schema||pack.revision!==revision||pack.region!==region||pack.worldSize!==worldSize||pack.cellSize!==cellSize||!Number.isInteger(pack.maxReach)||pack.maxReach<1||pack.maxReach>100)throw Error('Invalid pack')
const known={'dayzOffline.chernarusplus/mapgrouppos.xml':'1fed6da045c48299154765c1c68a39fee5016654','dayzOffline.chernarusplus/mapgroupproto.xml':'7410da1251b5d28f598e328b9addc16a5d527f21'}
if(pack.sourceFiles.length!==2||pack.sourceFiles.some(f=>known[f.path]!==f.gitBlobSha1))throw Error('Wrong CE source blobs')
const payloads=new Map(),cells={},ids=new Set(),counts={}
const grid=v=>Math.min(Math.floor(v/cellSize),Math.ceil(worldSize/cellSize)-1)
const valid=v=>Number.isFinite(v)&&v>=0&&v<=worldSize
for(const [key,features] of Object.entries(pack.shards)){
  if(!/^\d+:\d+$/.test(key)||!Array.isArray(features)||!features.length)throw Error('Invalid cell')
  const [x,z]=key.split(':').map(Number)
  for(const f of features){
    const points=pack.prototypes[f.className]
    if(!Number.isSafeInteger(f.id)||f.id<0||ids.has(f.id)||!valid(f.x)||!valid(f.z)||!Number.isFinite(f.y)||!Number.isFinite(f.angle)||grid(f.x)!==x||grid(f.z)!==z||
      !Number.isFinite(f.yMin)||!Number.isFinite(f.yMax)||f.yMin>f.yMax||!Array.isArray(points)||points.length!==f.pointCount||!Array.isArray(f.hull)||f.hull.length<3)throw Error('Invalid feature')
    const a=f.angle*Math.PI/180,c=Math.cos(a),s=Math.sin(a)
    const actual=points.map(([lx,ly,lz])=>[f.x+lx*s+lz*c,f.z-lx*c+lz*s,f.y+ly])
    if(actual.some(p=>!p.every(Number.isFinite)))throw Error('Invalid prototype')
    if(Math.abs(Math.min(...actual.map(p=>p[2]))-f.yMin)>.001||Math.abs(Math.max(...actual.map(p=>p[2]))-f.yMax)>.001)throw Error('Wrong Y extrema')
    if(f.hull.some(p=>!Array.isArray(p)||p.length!==2||!p.every(valid)||Math.hypot(p[0]-f.x,p[1]-f.z)>pack.maxReach||
      !actual.some(q=>Math.hypot(p[0]-q[0],p[1]-q[1])<=.001)))throw Error('Hull vertex not actual projected point')
    for(let i=0;i<f.hull.length;i++){const u=f.hull[i],v=f.hull[(i+1)%f.hull.length];if(actual.some(q=>(v[0]-u[0])*(q[1]-u[1])-(v[1]-u[1])*(q[0]-u[0])<-.002*Math.hypot(v[0]-u[0],v[1]-u[1])))throw Error('Hull fails to contain points')}
    ids.add(f.id);counts[f.className]=(counts[f.className]||0)+1
  }
  const file='chernarus/x'+x+'/z'+z+'.json',bytes=json({schema,revision,region,cellX:x,cellZ:z,features})
  payloads.set(file,bytes);cells[key]={url:'/maps/loot-extents/'+file,count:features.length,sha256:sha(bytes)}
}
if(ids.size!==pack.count||Object.entries(pack.classes).some(([k,v])=>counts[k]!==v))throw Error('Count mismatch')
payloads.set('manifest.json',json({schema,revision,region,worldSize,cellSize,maxReach:pack.maxReach,count:pack.count,cells,sourceFiles:pack.sourceFiles,license:index.license,source:index.source,noticeUrl:'/maps/LOOT-EXTENTS-NOTICE.txt'}))
const stage=output+'.stage-'+process.pid,backup=output+'.backup-'+process.pid
try{
  await mkdir(stage,{recursive:true})
  for(const [name,bytes] of payloads){const file=path.join(stage,name);await mkdir(path.dirname(file),{recursive:true});await writeFile(file,bytes)}
  try{await rename(output,backup)}catch(e){if(e.code!=='ENOENT')throw e}
  try{await rename(stage,output)}catch(e){try{await rename(backup,output)}catch{}throw e}
  await rm(backup,{recursive:true,force:true})
}finally{await rm(stage,{recursive:true,force:true})}
console.log('Generated '+(payloads.size-1)+' Chernarus CE loot extents shards')
