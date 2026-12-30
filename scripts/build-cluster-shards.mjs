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
    const content = json(shard)
    payloads.set(region+'/x'+x+'/z'+z+'.json',content)
    cells[key] = {...cell,sha256:sha256(content)}
    generated++
  }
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
