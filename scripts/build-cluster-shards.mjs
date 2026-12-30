import { createHash } from 'node:crypto'
import { existsSync } from 'node:fs'
import { mkdir, readFile, rename, rm, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { gunzipSync } from 'node:zlib'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const source = path.join(root, 'data/cluster-packs')
const maps = path.join(root, 'public/maps')
const output = path.join(maps, 'clusters')
const schema = 'dayz-ce-clusters-v1'
const regions = ['chernarus', 'livonia', 'sakhal', 'nasdara']
const kindKeys = ['vegetation', 'fruit', 'path', 'rail']
const sha256 = value => createHash('sha256').update(value).digest('hex')
const rawIndex = await readFile(path.join(source, 'index.json'))
const index = JSON.parse(rawIndex)
if (index.schema !== schema || !/^[a-f0-9]{40}$/.test(index.revision)) throw new Error('Invalid cluster pack index')
const fingerprint = sha256(Buffer.concat([rawIndex, await readFile(fileURLToPath(import.meta.url))]))
const json = value => Buffer.from(JSON.stringify(value) + '\n')
const payloads = new Map()
const regionManifest = {}
let generated = 0

// Verify every compressed pack *before* considering a cache hit.
// Build the canonical content payloads so a malformed/modified output is never accepted by mere existence.
for (const region of regions) {
  const packed = await readFile(path.join(source, region + '.json.gz'))
  if (sha256(packed) !== index.packSha256[region]) throw new Error('Cluster source hash mismatch: ' + region)
  const pack = JSON.parse(gunzipSync(packed))
  if (pack.schema !== schema || pack.revision !== index.revision || pack.region !== region) throw new Error('Invalid cluster pack: ' + region)
  const meta = pack.metadata
  if (![12800,15360,16384].includes(meta.worldSize) || meta.cellSize !== 2048) throw new Error('Invalid cluster world dimensions')
  if (meta.summaryUrl !== '/maps/clusters/' + region + '/summary.json') throw new Error('Invalid cluster summary URL')
  const expected = Object.values(meta.counts).reduce((sum,n)=>sum+n,0)
  if (expected !== Object.values(meta.cells).reduce((sum,c)=>sum+c.count,0)) throw new Error('Cluster cell total mismatch')
  for (const kind of kindKeys) {
    if (!Number.isInteger(meta.counts[kind]) || meta.counts[kind] < 0 ||
        meta.counts[kind] !== pack.summary.cells.reduce((sum,c)=>sum+c[kind],0)) throw new Error('Cluster summary count mismatch')
  }
  const models = new Map((meta.roadModels ?? []).map(model => [model.path,model]))
  let footprints = 0, straightFootprints = 0
  if (!Number.isInteger(meta.straightFootprintCount) || meta.straightFootprintCount < 0 || meta.straightFootprintCount > meta.segmentCount) throw new Error('Invalid straight footprint count')
  if (!Number.isInteger(meta.footprintCount) || meta.footprintCount < 0) throw new Error('Invalid footprint count')
  const summaryBytes = json(pack.summary)
  payloads.set(region+'/summary.json',summaryBytes)
  const cells = {}
  for (const [key,cell] of Object.entries(meta.cells)) {
    if (!/^\d+:\d+$/.test(key)) throw new Error('Invalid cluster cell key')
    const [x,z] = key.split(':').map(Number)
    if (x >= Math.ceil(meta.worldSize/meta.cellSize) || z >= Math.ceil(meta.worldSize/meta.cellSize) ||
      cell.url !== '/maps/clusters/'+region+'/x'+x+'/z'+z+'.json') throw new Error('Invalid cluster cell bounds')
    const shard = pack.shards[key]
    if (!shard || shard.region!==region || shard.revision!==index.revision || shard.cellX!==x || shard.cellZ!==z ||
      !Array.isArray(shard.points) || !Array.isArray(shard.vegetation) ||
      cell.count!==shard.points.length+shard.vegetation.reduce((sum,v)=>sum+v.count,0)) throw new Error('Cluster shard metadata mismatch')
    for (const point of shard.points) {
      if (Object.hasOwn(point,'straightFootprint')) {
        straightFootprints++
        const model = models.get(meta.segmentModels?.[point.name])
        const proof = model?.straightTopology
        const local = model?.localStraightFootprint, ring=point.straightFootprint
        if(point.kind!=='path'||point.footprint||!Array.isArray(point.segment)||point.segment.length!==2||
           !model||!/^[a-f0-9]{64}$/.test(model.sha256)||!/^[a-f0-9]{40}$/.test(model.gitBlobSha1)||
           proof?.resolution!==0||!Number.isInteger(proof.faceCount)||proof.faceCount<2||
           !Number.isInteger(proof.boundaryVertexCount)||proof.boundaryVertexCount<4||proof.boundaryVertexCount>64||
           !Number.isInteger(proof.vertexCount)||proof.vertexCount<proof.boundaryVertexCount||
           !Number.isFinite(proof.areaM2)||proof.areaM2<=0||
           !Number.isFinite(proof.rectangleAreaM2)||Math.abs(proof.rectangleAreaM2-proof.areaM2)>Math.max(.0001,proof.rectangleAreaM2*1e-6)||
           !Number.isFinite(proof.widthM)||proof.widthM<.5||proof.widthM>40||
           ![point.x,point.z,point.a].every(Number.isFinite)||!Array.isArray(local)||!Array.isArray(ring)||local.length!==5||ring.length!==5)
          throw new Error('Invalid straight footprint model')
        const a=point.a*Math.PI/180,c=Math.cos(a),s=Math.sin(a)
        for(let i=0;i<5;i++){
          const pair=ring[i],sourcePair=local[i]
          if(!Array.isArray(pair)||pair.length!==2||!pair.every(v=>Number.isFinite(v)&&v>=0&&v<=meta.worldSize)||
             !Array.isArray(sourcePair)||sourcePair.length!==2||!sourcePair.every(Number.isFinite)||Math.hypot(...sourcePair)>40)
            throw new Error('Invalid straight footprint vertex')
          const [lx,lz]=sourcePair
          if(Math.hypot(pair[0]-(point.x+lx*s+lz*c),pair[1]-(point.z-lx*c+lz*s))>=.025)
            throw new Error('Straight footprint projection mismatch')
        }
        const same=(a,b)=>a[0]===b[0]&&a[1]===b[1]
        if(!same(ring[0],ring[4])||!same(local[0],local[4])||new Set(ring.slice(0,4).map(p=>JSON.stringify(p))).size!==4)
          throw new Error('Invalid straight footprint closure')
        const [p0,p1,p2,p3]=local
        const width=p1[0]-p0[0],length=p2[1]-p1[1]
        if(!(width>=.5&&width<=40&&length>=4&&length<=32)||
           p0[1]!==p1[1]||p1[0]!==p2[0]||p2[1]!==p3[1]||p3[0]!==p0[0]||
           Math.abs(width-proof.widthM)>.000002||Math.abs(width*length-proof.rectangleAreaM2)>.000002)
          throw new Error('Invalid local straight rectangle')
      }
      if (!Object.hasOwn(point,'footprint')) continue
      footprints++
      const model = models.get(meta.footprintModels?.[point.name])
      const proof = model?.topology
      if (point.kind!=='path' || point.segment || !model || !/^[a-f0-9]{64}$/.test(model.sha256) ||
          !/^[a-f0-9]{40}$/.test(model.gitBlobSha1) || proof?.resolution!==0 ||
          !Number.isInteger(proof.boundaryVertexCount) || proof.boundaryVertexCount<6 || proof.boundaryVertexCount>64 ||
          !Number.isInteger(proof.vertexCount) || proof.vertexCount<proof.boundaryVertexCount ||
          !Number.isInteger(proof.faceCount) || proof.faceCount<2 ||
          !Number.isFinite(proof.areaM2) || proof.areaM2<=0 ||
          !Array.isArray(point.footprint) || point.footprint.length!==1 ||
          !Array.isArray(model.localFootprint) || model.localFootprint.length!==1 ||
          ![point.x,point.z,point.a].every(Number.isFinite)) throw new Error('Invalid footprint model')
      const ring=point.footprint[0],local=model.localFootprint[0]
      if (!Array.isArray(ring)||!Array.isArray(local)||ring.length!==proof.boundaryVertexCount+1||local.length!==ring.length)
        throw new Error('Invalid footprint boundary count')
      const a=point.a*Math.PI/180,c=Math.cos(a),s=Math.sin(a)
      const unique=new Set()
      for(let i=0;i<ring.length;i++){
        const pair=ring[i],sourcePair=local[i]
        if(!Array.isArray(pair)||pair.length!==2||!pair.every(v=>Number.isFinite(v)&&v>=0&&v<=meta.worldSize)||
           !Array.isArray(sourcePair)||sourcePair.length!==2||!sourcePair.every(Number.isFinite)||
           Math.hypot(...sourcePair)>40) throw new Error('Invalid footprint vertex')
        const [lx,lz]=sourcePair
        if(Math.hypot(pair[0]-(point.x+lx*s+lz*c),pair[1]-(point.z-lx*c+lz*s))>=.025)
          throw new Error('Footprint projection mismatch')
        if(i<ring.length-1)unique.add(JSON.stringify(pair))
      }
      if(unique.size!==ring.length-1||ring.at(-1)[0]!==ring[0][0]||ring.at(-1)[1]!==ring[0][1]||
         local.at(-1)[0]!==local[0][0]||local.at(-1)[1]!==local[0][1]) throw new Error('Invalid footprint closure')
    }
    const content = json(shard)
    payloads.set(region+'/x'+x+'/z'+z+'.json',content)
    cells[key] = {...cell,sha256:sha256(content)}
    generated++
  }
  if (footprints!==meta.footprintCount) throw new Error('Cluster footprint count mismatch')
  if (straightFootprints!==meta.straightFootprintCount) throw new Error('Cluster straight footprint count mismatch')
  regionManifest[region] = {...meta,summarySha256:sha256(summaryBytes),cells}
}
payloads.set('manifest.json',json({
  schema,revision:index.revision,fingerprint,license:index.license,source:index.source,
  noticeUrl:'/maps/CLUSTERS-NOTICE.txt',regions:regionManifest,
}))

// A cache hit means that every expected byte, including the canonical manifest, matches the validated source packs.
async function validCache() {
  if (!existsSync(path.join(output,'manifest.json'))) return false
  try {
    for (const [rel,content] of payloads) {
      const current = await readFile(path.join(output,rel))
      if (current.length!==content.length || !current.equals(content)) return false
    }
    return true
  } catch { return false }
}
if (!process.argv.includes('--force') && await validCache()) {
  console.log('Official CE cluster shards already up to date (all packs and generated files verified).')
  process.exit(0)
}

const stage = path.join(maps, '.clusters-stage-' + process.pid)
const backup = path.join(maps, '.clusters-backup-' + process.pid)
await mkdir(stage, { recursive:true })
try {
  for (const [rel,content] of payloads) {
    const file = path.join(stage,rel)
    await mkdir(path.dirname(file),{recursive:true})
    await writeFile(file,content)
  }
  await rm(backup,{recursive:true,force:true})
  if (existsSync(output)) await rename(output,backup)
  try {
    await rename(stage,output)
  } catch (error) {
    if (existsSync(backup)) await rename(backup,output)
    throw error
  }
  await rm(backup,{recursive:true,force:true})
  console.log('Generated official CE cluster data: '+generated+' detail shards + 4 summaries.')
} catch(error) {
  await rm(stage,{recursive:true,force:true})
  throw error
}
