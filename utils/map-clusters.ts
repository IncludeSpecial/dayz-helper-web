export const clusterKinds = ['vegetation', 'fruit', 'path', 'rail'] as const
export type ClusterKind = typeof clusterKinds[number]
export type Counts = Record<ClusterKind, number>
export type ClusterCell = { url: string; count: number }
export type ClusterRegion = { worldSize: number; cellSize: number; summaryUrl: string; cells: Record<string, ClusterCell>; counts: Counts }
export type ClusterManifest = { revision: string; schema: 'dayz-ce-clusters-v1'; regions: Record<string, ClusterRegion> }
export type ClusterSummary = { gridSize: number; cells: Array<{ x: number; z: number } & Counts> }
export type ClusterDetails = { points: Array<{ x: number; z: number; kind: Exclude<ClusterKind, 'vegetation'>; name: string; segment?: [[number, number], [number, number]]; footprint?: [number, number][][]; straightFootprint?: [number, number][]; sampleAxis?: [[number,number],[number,number]] }>; vegetation: Array<{ x: number; z: number; count: number }> }
type RecordValue = Record<string, unknown>
const record = (value: unknown): value is RecordValue => !!value && typeof value === 'object' && !Array.isArray(value)
const count = (value: unknown): value is number => typeof value === 'number' && Number.isSafeInteger(value) && value >= 0
const coordinate = (value: unknown, world: number): value is number => typeof value === 'number' && Number.isFinite(value) && value >= 0 && value <= world
const counts = (value: unknown): value is Counts => record(value) && clusterKinds.every(kind => count(value[kind]))
function fail(): never { throw new Error('Invalid CE cluster data') }

export function parseClusterManifest(value: unknown, terrains: ReadonlyArray<{id: string; size: number}>): ClusterManifest {
  if (!record(value) || value.schema !== 'dayz-ce-clusters-v1' || typeof value.revision !== 'string' || !value.revision || !record(value.regions)) return fail()
  const regions: Record<string, ClusterRegion> = {}
  for (const terrain of terrains) {
    const raw = value.regions[terrain.id]
    if (raw === undefined) continue
    if (!record(raw) || raw.worldSize !== terrain.size || raw.cellSize !== 2048 || raw.summaryUrl !== '/maps/clusters/' + terrain.id + '/summary.json' || !record(raw.cells) || !counts(raw.counts)) return fail()
    const cells: Record<string, ClusterCell> = {}
    for (const [key, cell] of Object.entries(raw.cells)) {
      if (!/^\d+:\d+$/.test(key) || !record(cell)) return fail()
      const [x,z] = key.split(':').map(Number)
      if (x >= Math.ceil(terrain.size / 2048) || z >= Math.ceil(terrain.size / 2048) || cell.url !== '/maps/clusters/' + terrain.id + '/x' + x + '/z' + z + '.json' || !count(cell.count)) return fail()
      cells[key] = { url: cell.url, count: cell.count }
    }
    regions[terrain.id] = { worldSize: terrain.size, cellSize: 2048, summaryUrl: raw.summaryUrl, cells, counts: raw.counts }
  }
  return { revision: value.revision, schema: 'dayz-ce-clusters-v1', regions }
}
export function parseClusterSummary(value: unknown, revision: string, region: string, world: number): ClusterSummary {
  if (!record(value) || value.region !== region || value.revision !== revision || value.gridSize !== 256 || !Array.isArray(value.cells)) return fail()
  const cells: ClusterSummary['cells'] = []
  for (const row of value.cells) {
    if (!record(row) || !coordinate(row.x, world) || !coordinate(row.z, world) || row.x % 256 || row.z % 256 || !counts(row)) return fail()
    cells.push({ x: (row as Counts & { x: number }).x, z: (row as Counts & { z: number }).z, vegetation: row.vegetation, fruit: row.fruit, path: row.path, rail: row.rail })
  }
  return { gridSize: 256, cells }
}
export function parseClusterDetails(value: unknown, revision: string, region: string, world: number, xCell: number, zCell: number): ClusterDetails {
  if (!record(value) || value.revision !== revision || value.region !== region || value.cellX !== xCell || value.cellZ !== zCell || !Array.isArray(value.points) || !Array.isArray(value.vegetation)) return fail()
  // Source centres are quantized to 0.01 m after cell assignment. A point
  // rounded to a shared boundary may legitimately belong to either adjacent cell.
  const inside = (x: unknown, z: unknown) => coordinate(x, world) && coordinate(z, world) &&
    x >= xCell * 2048 && x <= (xCell + 1) * 2048 && z >= zCell * 2048 && z <= (zCell + 1) * 2048
  const points: ClusterDetails['points'] = []
  for (const row of value.points) {
    if (!record(row) || !coordinate(row.x, world) || !coordinate(row.z, world) || !inside(row.x, row.z) || !['fruit', 'path', 'rail'].includes(String(row.kind)) || typeof row.name !== 'string') return fail()
    let segment: ClusterDetails['points'][number]['segment']
    if (row.segment !== undefined) {
      if (row.kind !== 'path' || !Array.isArray(row.segment) || row.segment.length !== 2 ||
        !row.segment.every(pair => Array.isArray(pair) && pair.length === 2 && coordinate(pair[0], world) && coordinate(pair[1], world))) return fail()
      segment = row.segment as [[number, number], [number, number]]
    }
    let footprint: ClusterDetails['points'][number]['footprint']
    if (row.footprint !== undefined) {
      // Only a verified, closed exterior ring of a single source model. The
      // 64 m limit matches the neighbor shard viewport buffer.
      if (row.kind !== 'path' || segment || !Array.isArray(row.footprint) || row.footprint.length !== 1) return fail()
      const ring: unknown = row.footprint[0]
      if (!Array.isArray(ring) || ring.length < 4 || ring.length > 65 ||
          !ring.every(pair => Array.isArray(pair) && pair.length === 2 && coordinate(pair[0],world) && coordinate(pair[1],world) &&
            Math.hypot(pair[0] - (row.x as number), pair[1] - (row.z as number)) <= 64)) return fail()
      const pairs = ring as [number,number][]
      if (pairs[0][0] !== pairs.at(-1)![0] || pairs[0][1] !== pairs.at(-1)![1]) return fail()
      const area = pairs.slice(0,-1).reduce((sum,p,i)=>sum+(p[0]-Number(row.x))*(pairs[i+1][1]-Number(row.z))-(pairs[i+1][0]-Number(row.x))*(p[1]-Number(row.z)),0)
      if (Math.abs(area) < .001) return fail()
      footprint = [pairs]
    }
    let straightFootprint: ClusterDetails['points'][number]['straightFootprint']
    if (row.straightFootprint !== undefined) {
      // The rectangular source mesh is a closed exterior ring and coexists
      // with the previously verified center segment for the same path part.
      const ring: unknown = row.straightFootprint
      if (row.kind !== 'path' || !segment || footprint || !Array.isArray(ring) || ring.length !== 5 ||
          !ring.every(pair=>Array.isArray(pair) && pair.length===2 && coordinate(pair[0],world) && coordinate(pair[1],world) &&
            Math.hypot(pair[0]-Number(row.x),pair[1]-Number(row.z))<=64)) return fail()
      const pairs=ring as [number,number][]
      if (pairs[0][0]!==pairs[4][0] || pairs[0][1]!==pairs[4][1]) return fail()
      const edges=pairs.slice(0,4).map((p,i)=>[pairs[i+1][0]-p[0],pairs[i+1][1]-p[1]])
      // Rectangles stay perpendicular and consistently oriented after
      // centimetre precision quantization. Reject folds and degeneracy.
      for (let i=0;i<4;i++) {
        const a=edges[i], b=edges[(i+1)%4]
        const lenA=Math.hypot(...a),lenB=Math.hypot(...b)
        const cross=a[0]*b[1]-a[1]*b[0]
        if (lenA<.05 || lenB<.05 || Math.abs(cross)<.001 ||
          Math.abs(a[0]*b[0]+a[1]*b[1])>.03*(lenA+lenB) ||
          (i && Math.sign(cross)!==Math.sign(edges[0][0]*edges[1][1]-edges[0][1]*edges[1][0]))) return fail()
      }
      if (Math.hypot(segment[0][0]-segment[1][0],segment[0][1]-segment[1][1])<.05) return fail()
      straightFootprint=pairs
    }
    let sampleAxis: ClusterDetails['points'][number]['sampleAxis']
    if (row.sampleAxis !== undefined) {
      // Only a conservative longitudinal axis of a Chernarus CE sample set,
      // centred at the actual placement. Local sign/individual sample
      // coordinates are not asserted, and axes are not network edges.
      const axis=row.sampleAxis
      if (region!=='chernarus' || !['path','rail'].includes(String(row.kind)) || segment || footprint || straightFootprint ||
          !Array.isArray(axis) || axis.length!==2 ||
          !axis.every(pair=>Array.isArray(pair)&&pair.length===2&&coordinate(pair[0],world)&&coordinate(pair[1],world)&&Math.hypot(pair[0]-Number(row.x),pair[1]-Number(row.z))<=16)) return fail()
      const [a,b]=axis as [[number,number],[number,number]]
      if(Math.hypot(a[0]-b[0],a[1]-b[1])<.05 || Math.hypot((a[0]+b[0])/2-Number(row.x),(a[1]+b[1])/2-Number(row.z))>.03)return fail()
      sampleAxis=[a,b]
    }
    // Never accept the obsolete unverified transformed sample points.
    if(row.samples!==undefined)return fail()
    points.push({ x: row.x, z: row.z, kind: row.kind as ClusterDetails['points'][number]['kind'], name: row.name, segment, footprint, straightFootprint, sampleAxis })
  }
  const vegetation: ClusterDetails['vegetation'] = []
  for (const row of value.vegetation) {
    if (!record(row) || !coordinate(row.x, world) || !coordinate(row.z, world) || !inside(row.x, row.z) || row.x % 64 || row.z % 64 || !count(row.count)) return fail()
    vegetation.push({ x: row.x, z: row.z, count: row.count })
  }
  return { points, vegetation }
}
export function visibleClusterKeys(region: ClusterRegion, box: { minX: number; maxX: number; minZ: number; maxZ: number }): string[] {
  const keys: string[] = []
  const max = Math.ceil(region.worldSize / region.cellSize) - 1
  const minX = Math.max(0, Math.floor(box.minX / region.cellSize)), maxX = Math.min(max, Math.floor(box.maxX / region.cellSize))
  const minZ = Math.max(0, Math.floor(box.minZ / region.cellSize)), maxZ = Math.min(max, Math.floor(box.maxZ / region.cellSize))
  for (let x = minX; x <= maxX; x++) for (let z = minZ; z <= maxZ; z++) if (region.cells[x + ':' + z]) keys.push(x + ':' + z)
  return keys
}
