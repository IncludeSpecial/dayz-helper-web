/** Build static viewport shards from existing licensed CE object points only. */
import { createHash } from 'node:crypto'
import { mkdir, mkdtemp, readFile, readdir, rename, rm, stat, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import Flatbush from 'flatbush'

export const SCHEMA = 'dayz-ce-shards-v1'
export const CELL_SIZE = 2048
const CONFIGS = { chernarus: 15360, livonia: 12800, sakhal: 15360, nasdara: 16384 }
const slug = /^[a-z0-9][a-z0-9_-]*$/
const sha = value => createHash('sha256').update(value).digest('hex')

function requireString(value, label) {
  if (typeof value !== 'string' || value.length < 1 || value.length > 2000) throw new Error('Invalid ' + label)
  return value
}
function finite(value, min, max, label) {
  if (!Number.isFinite(value) || value < min || value > max) throw new Error('Invalid ' + label)
  return value
}

export function shardDataset(region, worldSize, input, { cellSize = CELL_SIZE, pointDataSha256 = 'synthetic' } = {}) {
  if (!slug.test(region) || !Number.isInteger(worldSize) || worldSize <= 0 || !Number.isInteger(cellSize) || cellSize <= 0) throw new Error('Invalid shard geometry')
  const side = Math.ceil(worldSize / cellSize)
  if (side > 512) throw new Error('Too many cells')
  if (!input || !Array.isArray(input.categories) || !Array.isArray(input.points)) throw new Error('Invalid CE source')
  const revision = requireString(input.revision, 'revision')
  const categories = []
  const counts = new Map()
  for (const cat of input.categories) {
    if (!cat || typeof cat.id !== 'string' || !slug.test(cat.id) || counts.has(cat.id) || !Number.isInteger(cat.count) || cat.count < 0) throw new Error('Invalid/duplicate category')
    requireString(cat.label, 'category label')
    requireString(cat.color, 'category color')
    categories.push({ id: cat.id, label: cat.label, color: cat.color, count: cat.count })
    counts.set(cat.id, 0)
  }
  if (input.points.length > 1_000_000) throw new Error('Too many points for this build')
  const index = input.points.length > 0 ? new Flatbush(input.points.length) : null
  let maxRadius = 0
  const points = input.points.map((p, sourceIndex) => {
    if (!p || !counts.has(p.category)) throw new Error('Unknown point category at sourceIndex ' + sourceIndex)
    const x = finite(p.x, 0, worldSize, 'x')
    const z = finite(p.z, 0, worldSize, 'z')
    const radius = p.radius === undefined ? 0 : finite(p.radius, 0, worldSize, 'radius')
    maxRadius = Math.max(maxRadius, radius)
    requireString(p.label, 'point label')
    if (p.detail !== undefined) requireString(p.detail, 'point detail')
    if (p.displayLabel !== undefined) requireString(p.displayLabel, 'point display label')
    if (p.eventGroup !== undefined && (p.category !== 'events' || typeof p.eventGroup !== 'string' || !/^[A-Za-z0-9_]{1,128}$/.test(p.eventGroup))) throw new Error('Invalid event group')
    counts.set(p.category, counts.get(p.category) + 1)
    index?.add(x-radius, z-radius, x+radius, z+radius)
    // Preserve source order and exact x/z float values for compatible lookup.
    return { ...p, sourceIndex }
  })
  for (const category of categories) if (counts.get(category.id) !== category.count) throw new Error('Category count mismatch: ' + category.id)
  index?.finish()

  const cells = {}
  const shards = new Map()
  const seen = new Set()
  for (let x = 0; x < side; x++) for (let z = 0; z < side; z++) {
    const bounds = [x*cellSize,z*cellSize,Math.min(worldSize,(x+1)*cellSize),Math.min(worldSize,(z+1)*cellSize)]
    // Flatbush intersects inclusive bounds so radius zones reach adjacent cells.
    // The client must deduplicate repeated sourceIndex values across cells.
    const ids = index ? index.search(...bounds).sort((a,b)=>a-b) : []
    if (!ids.length) continue
    const key = x + ':' + z
    const relative = `${region}/x${x}/z${z}.json`
    const shard = { schema: SCHEMA, region, revision, pointDataSha256, x, z, points: ids.map(id=>points[id]) }
    const content = JSON.stringify(shard)+'\n'
    for (const id of ids) seen.add(id)
    cells[key] = { x, z, count: ids.length, bytes:Buffer.byteLength(content), url: '/maps/vector/' + relative }
    shards.set(relative, content)
  }
  if (seen.size !== points.length) throw new Error('Source points missing from spatial shards')

  return { descriptor: {
    region, revision, pointDataSha256, worldSize, cellSize, columns: side, rows: side,
    pointCount:points.length, maxRadius, categories, tierOverlay: input.tierOverlay ?? null,
    legacyUrl: '/maps/data/' + region + '.json', noticeUrl:'/maps/NOTICE.txt',
    license:'ADPL-SA', attribution:'© Bohemia Interactive a.s. — ADPL-SA',
    cells,
  }, shards }
}

async function exists(p) {
 try { await stat(p); return true } catch { return false }
}

export async function build({ mapsRoot = fileURLToPath(new URL('../public/maps/', import.meta.url)), force = false } = {}) {
  const sources = {}
  const hash = createHash('sha256')
  hash.update(await readFile(fileURLToPath(import.meta.url)))
  hash.update(JSON.stringify(CONFIGS))
  for (const region of Object.keys(CONFIGS)) {
    const raw = await readFile(path.join(mapsRoot,'data',region+'.json'))
    sources[region] = { raw, pointDataSha256:sha(raw) }
    hash.update(raw)
  }
  const fingerprint = hash.digest('hex')
  const output = path.join(mapsRoot,'vector')
  if (!force) {
    try {
      const current = JSON.parse(await readFile(path.join(output,'manifest.json'),'utf8'))
      if (current.schema === SCHEMA && current.fingerprint === fingerprint && Object.keys(current.regions).length === Object.keys(CONFIGS).length) {
        let complete = true
        for (const region of Object.keys(CONFIGS)) {
          const info = current.regions[region]
          if (!info || info.pointDataSha256 !== sources[region].pointDataSha256) {complete=false;break}
          for (const cell of Object.values(info.cells)) {
            const p=path.join(output,region,`x${cell.x}`,`z${cell.z}.json`)
            if (!(await exists(p)) || (await stat(p)).size !== cell.bytes) {complete=false;break}
          }
        }
        if (complete) { console.log('CE vector shards already up to date.');return }
      }
    } catch { /* Regenerate stale/incomplete output. */ }
  }
  const stage = await mkdtemp(path.join(mapsRoot,'.vector-stage-'))
  let backup
  try {
    const regions = {}
    for (const [region,worldSize] of Object.entries(CONFIGS)) {
      const { raw, pointDataSha256 }=sources[region]
      const { descriptor, shards }=shardDataset(region,worldSize,JSON.parse(raw.toString('utf8')),{pointDataSha256})
      regions[region]=descriptor
      for (const [relative, content] of shards) {
        const file=path.join(stage,relative)
        await mkdir(path.dirname(file),{recursive:true})
        await writeFile(file,content)
      }
      console.log(region,descriptor.pointCount,'points →',shards.size,'shards')
    }
    await writeFile(path.join(stage,'manifest.json'),JSON.stringify({
      schema: SCHEMA, fingerprint, coordinateSpace:'dayz-world-meters-southwest', cellSize:CELL_SIZE, regions,
    })+'\n')
    if (await exists(output)) { backup=await mkdtemp(path.join(mapsRoot,'.vector-backup-')); await rename(output,path.join(backup,'vector')) }
    try { await rename(stage,output) } catch (error) {if(backup)await rename(path.join(backup,'vector'),output); throw error}
    if (backup) await rm(backup,{recursive:true,force:true})
  } finally { await rm(stage,{recursive:true,force:true}) }
}

if (process.argv[1] && path.resolve(process.argv[1])===fileURLToPath(import.meta.url)) await build({ force:process.argv.includes('--force') })
