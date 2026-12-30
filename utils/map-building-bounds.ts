export type BuildingBounds = { className: string; sourceDate: string; ring: Array<[number,number]>; box: { minX: number; maxX: number; minZ: number; maxZ: number } }
const isRecord = (value: unknown): value is Record<string,unknown> => !!value && typeof value === 'object' && !Array.isArray(value)
export function parseBuildingBounds(data: unknown, world: number): BuildingBounds[] {
  if (!isRecord(data) || data.type !== 'FeatureCollection' || !Array.isArray(data.features) || data.features.length > 20000) throw new Error('Invalid building bounds')
  const result: BuildingBounds[] = []
  for (const feature of data.features) {
    if (!isRecord(feature) || feature.type !== 'Feature' || !isRecord(feature.geometry) || feature.geometry.type !== 'Polygon' ||
      !Array.isArray(feature.geometry.coordinates) || feature.geometry.coordinates.length !== 1 ||
      !isRecord(feature.properties) || feature.properties.approximate !== true ||
      typeof feature.properties.className !== 'string' || typeof feature.properties.sourceDate !== 'string' || !/^(2019|\d{2}\/\d{2}\/19(?:\s|$))/.test(feature.properties.sourceDate)) throw new Error('Invalid historical rectangle source')
    const ring = feature.geometry.coordinates[0]
    if (!Array.isArray(ring) || ring.length !== 5 || !ring.every((pair: unknown) => Array.isArray(pair) && pair.length === 2 && pair.every(c => typeof c === 'number' && Number.isFinite(c) && c >= 0 && c <= world)) ||
      ring[0][0] !== ring[4][0] || ring[0][1] !== ring[4][1]) throw new Error('Invalid rectangle ring')
    const corners = ring.slice(0,4)
    if (new Set(corners.map((p: number[]) => p.join(':'))).size !== 4) throw new Error('Degenerate rectangle')
    const [a,b,c,d] = corners
    // Rotation is allowed; reject crossed and arbitrary quadrilateral shapes.
    const u = [b[0]-a[0], b[1]-a[1]], v = [d[0]-a[0], d[1]-a[1]]
    const length = Math.hypot(...u)*Math.hypot(...v)
    if (length === 0 || Math.abs(u[0]*v[0]+u[1]*v[1]) / length > .03 ||
      Math.hypot(a[0]+c[0]-b[0]-d[0], a[1]+c[1]-b[1]-d[1]) > .12) throw new Error('Not a rectangle')
    const xs=ring.map((p:number[])=>p[0]), zs=ring.map((p:number[])=>p[1])
    result.push({ className: feature.properties.className, sourceDate: feature.properties.sourceDate, ring, box: { minX: Math.min(...xs), maxX: Math.max(...xs), minZ: Math.min(...zs), maxZ: Math.max(...zs) } })
  }
  return result
}
