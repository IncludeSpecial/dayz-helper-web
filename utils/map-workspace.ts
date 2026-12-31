import { dayzTerrains } from './dayz-version'
import type { PersonalMarker } from './native-map'

export type TerrainId = typeof dayzTerrains[number]['id']
export type MapMode = 'satellite' | 'schematic' | 'relief' | 'cartographic'
// Only these public presentation layers may travel in a share link. Search
// terms, private markers/routes, loot filters, and storage are never serialized.
export const publicCeLayers = ['ce:path', 'ce:rail', 'ce:fruit', 'ce:vegetation'] as const
export const publicReferenceLayers = ['ref:reference', 'ref:underground'] as const
export const publicNaturalLayers = ['natural:fresh-water', 'natural:sea', 'natural:water', 'natural:snow'] as const
// Only verified nonzero bits of the pinned Chernarus Usage grid. The viewer
// displays a single independent mask at a time; it never merges classifications.
export const publicUsageIds = ['Military', 'Police', 'Medic', 'Firefighter', 'Industrial', 'Farm', 'Coast', 'Village', 'Hunting', 'Lunapark', 'ContaminatedArea', 'Historical'] as const
export type PublicUsageLayer = `usage:${typeof publicUsageIds[number]}`
export const publicUsageLayers: readonly PublicUsageLayer[] = publicUsageIds.map<PublicUsageLayer>(id => `usage:${id}`)
export const isPublicUsageLayer = (value: unknown): value is PublicUsageLayer => typeof value === 'string' && (publicUsageLayers as readonly string[]).includes(value)
export const publicPoiIds = [
  'water', 'fuel', 'water-infra', 'landmark', 'medic', 'police', 'military', 'firefighter', 'hunting',
  'industrial', 'farm', 'town', 'village', 'coast', 'office', 'school', 'prison', 'underground', 'special',
  'historical', 'wreck', 'vehicles', 'events', 'contamination', 'contamination-event', 'fresh', 'hop', 'travel',
  'animal-predator', 'animal-game', 'animal-domestic', 'animal-ambient',
] as const
export type PublicMapLayer = typeof publicCeLayers[number] | typeof publicReferenceLayers[number] |
  typeof publicNaturalLayers[number] | PublicUsageLayer | `poi:${typeof publicPoiIds[number]}` |
  'exact-vegetation' | 'building-bounds' | 'estimated-y' | 'tier' | 'labels:spawn' | 'loot-extents' | 'origins:ce' | 'roads:raster-pilot' | 'seasonal:christmas-2026' | 'seasonal:christmas-2026-baseline'
const PUBLIC_MAP_LAYERS: readonly PublicMapLayer[] = [
  ...publicCeLayers, 'exact-vegetation', 'building-bounds', 'estimated-y', 'tier', 'labels:spawn', 'loot-extents', 'origins:ce', 'roads:raster-pilot', 'seasonal:christmas-2026', 'seasonal:christmas-2026-baseline',
  ...publicReferenceLayers, ...publicNaturalLayers, ...publicUsageLayers, ...publicPoiIds.map(id => `poi:${id}` as const),
]
const layerSet = new Set<string>(PUBLIC_MAP_LAYERS)
export function isPublicMapLayer(value: unknown): value is PublicMapLayer {
  return typeof value === 'string' && layerSet.has(value)
}
export function isPublicMapLayerForTerrain(value: unknown, region: TerrainId): value is PublicMapLayer {
  return isPublicMapLayer(value) && (value !== 'seasonal:christmas-2026' || region === 'sakhal' || region === 'nasdara') && (value !== 'seasonal:christmas-2026-baseline' || region === 'chernarus' || region === 'livonia') && (region === 'chernarus' || (value !== 'loot-extents' && value !== 'origins:ce' && value !== 'roads:raster-pilot' && !isPublicUsageLayer(value)))
}
export function normalizePublicMapLayers(values: readonly unknown[], region?: TerrainId): PublicMapLayer[] {
  const valid = new Set(values.filter((value): value is PublicMapLayer => region === undefined ? isPublicMapLayer(value) : isPublicMapLayerForTerrain(value, region)))
  const firstUsage = publicUsageLayers.find(id => valid.has(id))
  return PUBLIC_MAP_LAYERS.filter(id => valid.has(id) && (!isPublicUsageLayer(id) || id === firstUsage))
}
// Curated opt-in Chernarus presentation, only published public data. It does
// not imply complete roads, actual city centres or live potable-water state.
export const chernarusCartographicLayers: readonly PublicMapLayer[] = [
  'ce:path', 'ce:rail', 'ce:fruit', 'poi:water', 'poi:landmark', 'ref:reference', 'natural:fresh-water', 'natural:sea', 'labels:spawn',
]
// Neutral background is a different mode; keep the existing schematic preset
// unchanged for old links and user choices. Loot extents are separately opt-in.
export const chernarusNeutralCartographicLayers: readonly PublicMapLayer[] = [
  ...chernarusCartographicLayers, 'origins:ce', 'ce:vegetation', 'exact-vegetation',
]
export function parsePublicMapLayers(params: URLSearchParams, region?: TerrainId): PublicMapLayer[] | undefined {
  const values = params.getAll('layers')
  // No field = legacy link. Empty field = explicit display of no public layers.
  // Reject ambiguous repeats (rather than merging) and any unknown token.
  if (values.length !== 1) return undefined
  const raw = values[0]
  if (raw === '') return []
  if (raw.length > 1024) return undefined
  const tokens = raw.split(',')
  if (tokens.length > PUBLIC_MAP_LAYERS.length || !tokens.every(token => region === undefined ? isPublicMapLayer(token) : isPublicMapLayerForTerrain(token, region)) || new Set(tokens).size !== tokens.length || tokens.filter(isPublicUsageLayer).length > 1) return undefined
  return normalizePublicMapLayers(tokens, region)
}

export type SharedMapView = { region: TerrainId; mode: MapMode; x: number; z: number; zoom: number; layers?: readonly PublicMapLayer[] }

export const isTerrainId = (value: unknown): value is TerrainId => dayzTerrains.some(item => item.id === value)
export const isMapMode = (value: unknown): value is MapMode => value === 'satellite' || value === 'schematic' || value === 'relief' || value === 'cartographic'

export function isMapModeForTerrain(value: unknown, region: unknown): value is MapMode {
  return isTerrainId(region) && isMapMode(value) &&
    (value !== 'relief' || region === 'livonia') && (value !== 'cartographic' || region === 'chernarus')
}

export function parseSharedView(params: URLSearchParams): SharedMapView | null {
  const region = params.get('region'), mode = params.get('mode')
  if (!isTerrainId(region) || !isMapModeForTerrain(mode, region)) return null
  const values = ['x', 'z', 'zoom'].map(key => params.get(key))
  if (values.some(value => value === null || !value.trim())) return null
  const [x, z, zoom] = values.map(Number)
  const size = dayzTerrains.find(item => item.id === region)!.size
  if (![x, z, zoom].every(Number.isFinite) || x < 0 || z < 0 || x > size || z > size || zoom < -12 || zoom > 2) return null
  const layers = parsePublicMapLayers(params, region)
  return layers === undefined ? { region, mode, x, z, zoom } : { region, mode, x, z, zoom, layers }
}

export function buildSharedViewUrl(base: string, view: SharedMapView): string {
  if (!isMapModeForTerrain(view.mode, view.region)) throw new Error('Unsupported map mode for region')
  const url = new URL(base)
  url.search = ''
  url.hash = ''
  url.searchParams.set('region', view.region)
  url.searchParams.set('mode', view.mode)
  url.searchParams.set('x', String(Math.round(view.x * 10) / 10))
  url.searchParams.set('z', String(Math.round(view.z * 10) / 10))
  url.searchParams.set('zoom', String(Math.round(view.zoom * 4) / 4))
  if (view.layers !== undefined) url.searchParams.set('layers', normalizePublicMapLayers(view.layers, view.region).join(','))
  return url.toString()
}

// A valid v1 export may contain 1,000 labels of up to 80 UTF-16 code
// units. JSON escaping takes at most six bytes per unit, even before
// coordinates and indentation. The 1 MiB cap covers all such exports,
// while bounding reads and JSON parsing (same limit as route backups).
export const markerFileLimit = 1024 * 1024
export const markerFileLimitMessage = 'Файл меток превышает 1 МБ.'
export function encodeMarkerFile(region: TerrainId, markers: PersonalMarker[]): string {
  return JSON.stringify({ format: 'dayz-helper-markers', version: 1, region, markers: markers.map(({ label, x, y }) => ({ label, x, z: y })) }, null, 2)
}

export function decodeMarkerFile(raw: string, region: TerrainId): Array<{ label: string; x: number; z: number }> {
  if (raw.length > markerFileLimit || new TextEncoder().encode(raw).byteLength > markerFileLimit) throw new Error(markerFileLimitMessage)
  let parsed
  try { parsed = JSON.parse(raw) } catch { throw new Error('Файл меток не является корректным JSON.') }
  if (!parsed || parsed.format !== 'dayz-helper-markers' || parsed.version !== 1 || !Array.isArray(parsed.markers) || parsed.markers.length > 1000) throw new Error('Нужен файл личных меток DayZ Helper версии 1.')
  if (parsed.region !== region) throw new Error('Файл для другого региона. Сначала выберите соответствующую карту.')
  const size = dayzTerrains.find(item => item.id === region)!.size
  return parsed.markers.map((mark: any) => {
    if (!mark || typeof mark.label !== 'string' || !mark.label.trim() || mark.label.length > 80 || typeof mark.x !== 'number' || typeof mark.z !== 'number' || !Number.isFinite(mark.x) || !Number.isFinite(mark.z) || mark.x < 0 || mark.z < 0 || mark.x > size || mark.z > size) throw new Error('В файле есть метка с неверным названием или координатами.')
    return { label: mark.label.trim(), x: mark.x, z: mark.z }
  })
}
