/** Build static Leaflet CRS.Simple tiles from the existing authorized DayZ basemaps.
 * No network I/O; no inference of geography or added source detail.
 */
import { createHash } from 'node:crypto'
import { constants } from 'node:fs'
import { access, mkdir, mkdtemp, readFile, readdir, rename, rm, stat, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import sharp from 'sharp'

export const TILE_SIZE = 256
export const MIN_NATIVE_ZOOM = -12
const SCHEMA = 'dayz-leaflet-tiles-v2'
const SOURCE_REVISION = '7d5a0298ed1382d36e1d95c86f4b88b981961a5f'
const configs = [
  { region: 'chernarus', layer: 'satellite', worldSize: 15360, sourcePixels: 2048, filename: 'chernarus.webp' },
  { region: 'livonia', layer: 'satellite', worldSize: 12800, sourcePixels: 4096, filename: 'livonia.webp' },
  { region: 'sakhal', layer: 'satellite', worldSize: 15360, sourcePixels: 2048, filename: 'sakhal.webp' },
  { region: 'nasdara', layer: 'satellite', worldSize: 16384, sourcePixels: 2048, filename: 'nasdara.webp' },
  { region: 'livonia', layer: 'relief', worldSize: 12800, sourcePixels: 4096, filename: 'livonia-relief.webp' },
]
const WEBP = { quality: 90, alphaQuality: 100, effort: 3 }
const WEBP_NATIVE = { quality: 96, alphaQuality: 100, effort: 4 }

export function levelGeometry(worldSize, z, tilePixelSize = TILE_SIZE) {
  if (!Number.isFinite(worldSize) || worldSize <= 0 || !Number.isInteger(z) || !Number.isInteger(tilePixelSize) || tilePixelSize < TILE_SIZE || tilePixelSize > 512) throw new Error('Invalid CRS.Simple world size, zoom or physical tile size')
  const worldPixels = worldSize * 2 ** z
  // Grid indices and displayed tile geometry remain 256 CSS px even when the
  // images carry more physical pixels to preserve the available source detail.
  const side = Math.max(1, Math.ceil(worldPixels / TILE_SIZE))
  const rasterPixels = Math.max(1, Math.round(worldPixels * tilePixelSize / TILE_SIZE))
  return { z, worldPixels, tilePixelSize, rasterPixels, minX: 0, maxX: side - 1, minY: -side, maxY: -1, tileCount: side * side }
}

export function zoomRange(sourcePixels, worldSize) {
  const ratio = Math.log2(sourcePixels / worldSize)
  const maxDisplayZoom = Math.max(MIN_NATIVE_ZOOM, Math.floor(ratio * 4) / 4)
  // Leaflet requests the integer zoom rounded from the displayed map zoom.
  // Do not generate a native level which cannot be reached at this cap.
  return {
    minNativeZoom: MIN_NATIVE_ZOOM,
    maxNativeZoom: Math.round(maxDisplayZoom),
    maxDisplayZoom,
  }
}

function layerDescriptor(config) {
  const range = zoomRange(config.sourcePixels, config.worldSize)
  const levels = []
  for (let z = range.minNativeZoom; z <= range.maxNativeZoom; z++) {
    // At the highest usable level, carry the source detail in larger physical
    // tile images displayed in the same CSS tile grid. Do not invent detail:
    // this density depends solely on the original source pixel count.
    const physicalSize = z === range.maxNativeZoom
      ? Math.min(512, Math.max(TILE_SIZE, Math.floor(TILE_SIZE * config.sourcePixels / (config.worldSize * 2 ** z))))
      : TILE_SIZE
    levels.push(levelGeometry(config.worldSize, z, physicalSize))
  }
  return {
    region: config.region, layer: config.layer, worldSize: config.worldSize,
    sourcePixels: config.sourcePixels, sourceMetresPerPixel: config.worldSize / config.sourcePixels,
    ...range, levels,
    urlTemplate: `/maps/tiles/${config.region}/${config.layer}/z{z}/x{x}/y{y}.webp`,
    scheme: 'leaflet-crs-simple-signed',
    yAxis: 'northing-inverted',
    sourceRevision: SOURCE_REVISION,
    sourcePath: `/maps/detail/${config.filename}`,
    license: 'ADPL-SA',
    attribution: '© Bohemia Interactive a.s. — ADPL-SA',
    noticeUrl: '/maps/NOTICE.txt',
  }
}

function makeTile(raster, geometry, tx, ty) {
  // Leaflet CRS.Simple transforms [northing, easting] to [easting, -northing]
  // pixels at z=0. Thus the southwest origin at global (0,0) lands at the
  // BOTTOM-left of tile y=-1; highest/northern y is the most negative index.
  // The resized northernmost raster row begins at global y=-rasterPixels.
  const tilePixels = geometry.tilePixelSize
  const tile = Buffer.alloc(tilePixels * tilePixels * 4)
  const rasterSide = geometry.rasterPixels
  const gx = tx * tilePixels
  const gy = ty * tilePixels
  const srcX = gx
  const srcY = gy + rasterSide
  const width = Math.min(tilePixels, rasterSide - srcX)
  if (width <= 0) return tile
  const firstTileRow = Math.max(0, -srcY)
  const lastTileRow = Math.min(tilePixels, rasterSide - srcY)
  for (let row = firstTileRow; row < lastTileRow; row++) {
    const src = ((srcY + row) * rasterSide + srcX) * 4
    const dst = row * tilePixels * 4
    raster.copy(tile, dst, src, src + width * 4)
  }
  return tile
}

// Exports allow tests to exercise exactly the same geometry/rendering path
// with synthetic images in a temporary directory.
export async function generateLayer(config, source, outputRoot, { webpOptions = WEBP, quiet = false } = {}) {
  const meta = await sharp(source).metadata()
  if (meta.width !== config.sourcePixels || meta.height !== config.sourcePixels || meta.pages && meta.pages !== 1) {
    throw new Error(`Unexpected source dimensions for ${config.region}/${config.layer}: ${meta.width}×${meta.height}`)
  }
  const desc = layerDescriptor(config)
  for (const geometry of desc.levels) {
    const side = geometry.rasterPixels
    // Preserve more of the real source detail at the highest native level.
    // Overviews retain the lighter encoding; explicit synthetic test settings are honored.
    const encoding = webpOptions === WEBP && geometry.z === desc.maxNativeZoom ? WEBP_NATIVE : webpOptions
    // Decode one level at a time (largest current level ~164 MB raw RGBA).
    const { data: raster, info } = await sharp(source, { failOn: 'error' })
      .toColourspace('srgb').ensureAlpha()
      .resize(side, side, { fit: 'fill', kernel: sharp.kernel.lanczos3 })
      .raw().toBuffer({ resolveWithObject: true })
    if (info.channels !== 4 || info.width !== side || info.height !== side) throw new Error('Unexpected raw raster')
    for (let x = geometry.minX; x <= geometry.maxX; x++) {
      const col = path.join(outputRoot, config.region, config.layer, `z${geometry.z}`, `x${x}`)
      await mkdir(col, { recursive: true })
      const jobs = []
      for (let y = geometry.minY; y <= geometry.maxY; y++) {
        const tile = makeTile(raster, geometry, x, y)
        jobs.push(sharp(tile, { raw: { width: geometry.tilePixelSize, height: geometry.tilePixelSize, channels: 4 } })
          .webp(encoding).toFile(path.join(col, `y${y}.webp`)))
        // Bounded encoding concurrency even for large source images.
        if (jobs.length >= 4) await Promise.all(jobs.splice(0))
      }
      await Promise.all(jobs)
    }
    if (!quiet) console.log(`  ${config.region}/${config.layer} z${geometry.z}: ${geometry.tileCount}`)
  }
  return desc
}

async function hashInputs(sourceRoot) {
  const hash = createHash('sha256')
  hash.update(await readFile(fileURLToPath(import.meta.url)))
  hash.update(sharp.versions.sharp)
  for (const config of configs) {
    hash.update(JSON.stringify(config))
    hash.update(await readFile(path.join(sourceRoot, config.filename)))
  }
  return hash.digest('hex')
}

async function cachedValid(outputRoot, fingerprint) {
  try {
    const manifest = JSON.parse(await readFile(path.join(outputRoot, 'manifest.json'), 'utf8'))
    if (manifest.schema !== SCHEMA || manifest.fingerprint !== fingerprint || manifest.tileSize !== TILE_SIZE || !Array.isArray(manifest.layers) || manifest.layers.length !== configs.length) return false
    // Check expected columns and each filename; never trust a stale partial build.
    for (const config of configs) {
      const expected = layerDescriptor(config)
      const actual = manifest.layers.find(d => d.region === config.region && d.layer === config.layer)
      if (!actual || JSON.stringify(actual) !== JSON.stringify(expected)) return false
      for (const level of expected.levels) {
        for (let x = level.minX; x <= level.maxX; x++) {
          const col = path.join(outputRoot, config.region, config.layer, `z${level.z}`, `x${x}`)
          const files = new Set(await readdir(col))
          for (let y = level.minY; y <= level.maxY; y++) if (!files.has(`y${y}.webp`) || !(await stat(path.join(col,`y${y}.webp`))).size) return false
        }
      }
    }
    return true
  } catch {
    return false
  }
}

async function exists(p) {
  try { await access(p, constants.F_OK); return true } catch { return false }
}

export async function build({ mapsRoot = fileURLToPath(new URL('../public/maps/', import.meta.url)), force = false } = {}) {
  const sourceRoot = path.join(mapsRoot, 'detail')
  const outputRoot = path.join(mapsRoot, 'tiles')
  const fingerprint = await hashInputs(sourceRoot)
  if (!force && await cachedValid(outputRoot, fingerprint)) {
    console.log('Native raster tiles already up to date.')
    return
  }
  const stage = await mkdtemp(path.join(mapsRoot, '.tiles-stage-'))
  let backup
  try {
    const layers = []
    for (const config of configs) layers.push(await generateLayer(config, path.join(sourceRoot, config.filename), stage))
    await writeFile(path.join(stage, 'manifest.json'), JSON.stringify({
      schema: SCHEMA, fingerprint, tileSize: TILE_SIZE, layers,
    }, null, 2) + '\n')
    // Keep an older completed pyramid until the replacement finishes.
    if (await exists(outputRoot)) {
      backup = await mkdtemp(path.join(mapsRoot, '.tiles-backup-'))
      await rename(outputRoot, path.join(backup, 'tiles'))
    }
    try {
      await rename(stage, outputRoot)
    } catch (error) {
      if (backup) await rename(path.join(backup, 'tiles'), outputRoot)
      throw error
    }
    if (backup) await rm(backup, { recursive: true, force: true })
    console.log(`Generated ${layers.reduce((sum, d) => sum + d.levels.reduce((n, l) => n + l.tileCount, 0), 0)} native tiles.`)
  } finally {
    await rm(stage, { recursive: true, force: true })
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  await build({ force: process.argv.includes('--force') })
}
