import { dayzTerrains } from './dayz-version'
import type { PersonalMarker } from './native-map'

export type TerrainId = typeof dayzTerrains[number]['id']
export type MapMode = 'satellite' | 'schematic' | 'relief'
export type SharedMapView = { region: TerrainId; mode: MapMode; x: number; z: number; zoom: number }

export const isTerrainId = (value: unknown): value is TerrainId => dayzTerrains.some(item => item.id === value)
export const isMapMode = (value: unknown): value is MapMode => value === 'satellite' || value === 'schematic' || value === 'relief'

export function parseSharedView(params: URLSearchParams): SharedMapView | null {
  const region = params.get('region'), mode = params.get('mode')
  if (!isTerrainId(region) || !isMapMode(mode) || (mode === 'relief' && region !== 'livonia')) return null
  const values = ['x', 'z', 'zoom'].map(key => params.get(key))
  if (values.some(value => value === null || !value.trim())) return null
  const [x, z, zoom] = values.map(Number)
  const size = dayzTerrains.find(item => item.id === region)!.size
  if (![x, z, zoom].every(Number.isFinite) || x < 0 || z < 0 || x > size || z > size || zoom < -12 || zoom > 2) return null
  return { region, mode, x, z, zoom }
}

export function buildSharedViewUrl(base: string, view: SharedMapView): string {
  const url = new URL(base)
  url.search = ''
  url.hash = ''
  url.searchParams.set('region', view.region)
  url.searchParams.set('mode', view.mode)
  url.searchParams.set('x', String(Math.round(view.x * 10) / 10))
  url.searchParams.set('z', String(Math.round(view.z * 10) / 10))
  url.searchParams.set('zoom', String(Math.round(view.zoom * 4) / 4))
  return url.toString()
}

export const markerFileLimit = 256 * 1024
export function encodeMarkerFile(region: TerrainId, markers: PersonalMarker[]): string {
  return JSON.stringify({ format: 'dayz-helper-markers', version: 1, region, markers: markers.map(({ label, x, y }) => ({ label, x, z: y })) }, null, 2)
}

export function decodeMarkerFile(raw: string, region: TerrainId): Array<{ label: string; x: number; z: number }> {
  if (raw.length > markerFileLimit) throw new Error('Файл превышает 256 КБ.')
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
