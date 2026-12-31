export const seasonalLayerId = 'seasonal:christmas-2026' as const
export const seasonalStartDate = '2026-12-14'
export const seasonalEndDate = '2027-01-11'
export const seasonalRegionSizes = { sakhal: 15360, nasdara: 16384 } as const
export type SeasonalRegion = keyof typeof seasonalRegionSizes
export type SeasonalKind = 'tree' | 'sleigh'
export type SeasonalPoint = { x: number; z: number; kind: SeasonalKind }
const kinds = ['tree', 'sleigh'] as const
const definitions = {
  tree: { eventId: 'StaticChristmasTree', positionMode: 'uniform' },
  sleigh: { eventId: 'StaticSantaCrash', positionMode: 'fixed' },
} as const
const counts = { sakhal: { tree: 25, sleigh: 38 }, nasdara: { tree: 22, sleigh: 86 } } as const
const revision = '7d5a0298ed1382d36e1d95c86f4b88b981961a5f'
const object = (value: unknown): value is Record<string, unknown> => !!value && typeof value === 'object' && !Array.isArray(value)
export const isSeasonalRegion = (value: unknown): value is SeasonalRegion => value === 'sakhal' || value === 'nasdara'

// Announcement specifies calendar dates, not a server shutdown hour.
// Compare UTC dates and never infer real-time availability on Jan 11.
export function seasonalDateStatus(now = new Date()): 'upcoming' | 'announced' | 'archive' {
  const date = now.toISOString().slice(0, 10)
  return date < seasonalStartDate ? 'upcoming' : date > seasonalEndDate ? 'archive' : 'announced'
}

export function parseSeasonalPoints(raw: unknown, region: SeasonalRegion): SeasonalPoint[] {
  if (!isSeasonalRegion(region) || !object(raw) || raw.schema !== 'dayz-ce-seasonal-events-v1' || raw.edition !== 'christmas-2026' || raw.sourceRevision !== revision || raw.license !== 'ADPL-SA' || raw.announcedStartDate !== seasonalStartDate || raw.announcedEndDate !== seasonalEndDate || !object(raw.regions)) throw new Error('Invalid seasonal event dataset')
  const data = raw.regions[region], size = seasonalRegionSizes[region]
  if (!object(data) || data.worldSize !== size || !object(data.events)) throw new Error('Invalid seasonal region')
  const points: SeasonalPoint[] = []
  for (const kind of kinds) {
    const event = data.events[kind], definition = definitions[kind]
    if (!object(event) || event.eventId !== definition.eventId || event.positionMode !== definition.positionMode || !Array.isArray(event.points) || event.points.length !== counts[region][kind]) throw new Error('Invalid seasonal event')
    const seen = new Set<string>()
    for (const point of event.points) {
      if (!object(point) || typeof point.x !== 'number' || typeof point.z !== 'number' || !Number.isFinite(point.x) || !Number.isFinite(point.z) || point.x < 0 || point.z < 0 || point.x > size || point.z > size) throw new Error('Invalid seasonal coordinates')
      const key = `${point.x}:${point.z}`
      if (seen.has(key)) throw new Error('Duplicate seasonal coordinates')
      seen.add(key)
      points.push({kind, x: point.x, z: point.z})
    }
  }
  return points
}

// A separate share layer and dataset: standard mission examples must not be
// interpreted as the explicit Christmas mission coordinates above.
export const seasonalBaselineLayerId = 'seasonal:christmas-2026-baseline' as const
export const seasonalBaselineRegionSizes = { chernarus: 15360, livonia: 12800 } as const
export type SeasonalBaselineRegion = keyof typeof seasonalBaselineRegionSizes
export const isSeasonalBaselineRegion = (value: unknown): value is SeasonalBaselineRegion => value === 'chernarus' || value === 'livonia'
const baselineCounts = { chernarus: { tree: [13,13], sleigh: [21,21] }, livonia: { tree: [17,17], sleigh: [23,22] } } as const

export function parseSeasonalBaselineExamples(raw: unknown, region: SeasonalBaselineRegion): SeasonalPoint[] {
  if (!isSeasonalBaselineRegion(region) || !object(raw) || raw.schema !== 'dayz-ce-seasonal-baseline-examples-v1' || raw.provenance !== 'standard-mission-examples-not-verified-terrain-defaults' || raw.edition !== 'christmas-2026' || raw.sourceRevision !== revision || raw.license !== 'ADPL-SA' || raw.announcedStartDate !== seasonalStartDate || raw.announcedEndDate !== seasonalEndDate || !object(raw.regions)) throw new Error('Invalid standard mission examples')
  const data = raw.regions[region], size = seasonalBaselineRegionSizes[region]
  if (!object(data) || data.worldSize !== size || !object(data.events)) throw new Error('Invalid standard mission region')
  const points: SeasonalPoint[] = []
  for (const kind of kinds) {
    const event = data.events[kind], definition = definitions[kind], [rawCount, count] = baselineCounts[region][kind]
    if (!object(event) || event.eventId !== definition.eventId || event.positionMode !== definition.positionMode || event.rawCount !== rawCount || !Array.isArray(event.points) || event.points.length !== count) throw new Error('Invalid standard mission event')
    const seen = new Set<string>()
    for (const point of event.points) {
      if (!object(point) || typeof point.x !== 'number' || typeof point.z !== 'number' || !Number.isFinite(point.x) || !Number.isFinite(point.z) || point.x < 0 || point.z < 0 || point.x > size || point.z > size) throw new Error('Invalid standard mission coordinates')
      const key = `${point.x}:${point.z}`
      if (seen.has(key)) throw new Error('Duplicate standard mission coordinates')
      seen.add(key)
      points.push({kind, x: point.x, z: point.z})
    }
  }
  return points
}
