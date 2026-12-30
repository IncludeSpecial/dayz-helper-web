// Pinned, cell-exact ADPL-SA CE mask boundaries, not surveyed shoreline.
// Geometry coordinates remain game [x,z]; Leaflet callers map to [z,x].
export type WaterCellPoint = [number, number]
export type WaterCellRing = WaterCellPoint[]
export type WaterCellPolygon = WaterCellRing[]
export type WaterCells = { sea: WaterCellPolygon[]; fresh: WaterCellPolygon[] }
const REVISION = '7d5a0298ed1382d36e1d95c86f4b88b981961a5f'
const WORLD = 15360, GRID = 4096, CELL = 3.75
const expected = {
  sea: { source: 'water-sea.tga', blob: '4134e3829462e06b2e9e2bb73d428aaf02c71829', maskCells: 3912116,
    polygons: 31, holes: 51, boundaryEdges: 28708, vertices: 6020 },
  fresh: { source: 'water-fresh.tga', blob: 'ad0b0792ceaa82b9ed60a1e572126eb9cc6cb729', maskCells: 172676,
    polygons: 502, holes: 20, boundaryEdges: 45316, vertices: 7442 },
} as const
type RecordValue = Record<string, unknown>
const record = (v: unknown): v is RecordValue => !!v && typeof v === 'object' && !Array.isArray(v)
const validCoord = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v) &&
  v >= 0 && v <= WORLD && Number.isInteger(v / CELL)
const fail = (): never => { throw new Error('Invalid Chernarus CE water mask geometry') }
const same = (a: WaterCellPoint,b: WaterCellPoint) => a[0]===b[0]&&a[1]===b[1]
const vertexId=(x:number,z:number) => z*(GRID+1)+x

export function parseWaterCells(value: unknown): WaterCells {
  if (!record(value) || value.type !== 'FeatureCollection' || !record(value.metadata) ||
      !Array.isArray(value.features) || value.features.length !== 2) return fail()
  const metadata=value.metadata
  if (metadata.schema!=='dayz-ce-water-cells-v1'||metadata.region!=='chernarus'||metadata.revision!==REVISION||
      metadata.license!=='ADPL-SA'||metadata.worldSize!==WORLD||metadata.gridSize!==GRID||metadata.cellSizeM!==CELL||
      !record(metadata.layers)) return fail()
  const result={} as WaterCells
  for (const feature of value.features) {
    if (!record(feature)||feature.type!=='Feature'||!record(feature.properties)||!record(feature.geometry)||
        feature.geometry.type!=='MultiPolygon'||!Array.isArray(feature.geometry.coordinates)) return fail()
    const kind=feature.properties.kind
    if ((kind!=='sea'&&kind!=='fresh')||Object.hasOwn(result,kind))return fail()
    const proof=expected[kind], layer=metadata.layers[kind]
    if (!record(layer)||layer.sourcePath!==`CETool/ChernarusPlus/layers/${proof.source}`||layer.gitBlobSha1!==proof.blob||
        layer.maskCells!==proof.maskCells||layer.polygons!==proof.polygons||layer.holes!==proof.holes||
        layer.boundaryEdges!==proof.boundaryEdges||layer.vertices!==proof.vertices||
        feature.properties.cellCount!==proof.maskCells||feature.properties.resolutionM!==CELL||
        feature.geometry.coordinates.length!==proof.polygons) return fail()
    const polygons:WaterCellPolygon[]=[]
    let vertices=0,holes=0,edges=0,totalArea2=0
    // Each unit cell boundary edge appears once in its source mask. Vertices
    // shared by separate rings at diagonal contacts are permitted; duplicate
    // edges or repeated vertices *within* a ring are not.
    const allEdges=new Set<number>()
    for(const polygon of feature.geometry.coordinates){
      if(!Array.isArray(polygon)||!polygon.length||polygon.length>proof.holes+1)return fail()
      holes+=polygon.length-1
      if(holes>proof.holes)return fail()
      const rings:WaterCellPolygon=[]
      for(let ri=0;ri<polygon.length;ri++){
        const raw=polygon[ri]
        if(!Array.isArray(raw)||raw.length<5||raw.length>proof.vertices+1||
           !raw.every(p=>Array.isArray(p)&&p.length===2&&validCoord(p[0])&&validCoord(p[1])))return fail()
        const ring=raw as WaterCellRing
        if(!same(ring[0]!,ring[ring.length-1]!))return fail()
        vertices+=ring.length-1
        if(vertices>proof.vertices)return fail()
        let area2=0; const visited=new Set<number>()
        for(let i=0;i<ring.length-1;i++){
          const [x0,z0]=ring[i]!.map(v=>v/CELL),[x1,z1]=ring[i+1]!.map(v=>v/CELL)
          if((x0===x1)===(z0===z1))return fail() // exactly one nonzero axis
          const length=Math.abs(x1-x0)+Math.abs(z1-z0)
          if(edges+length>proof.boundaryEdges)return fail()
          edges+=length;area2+=x0*z1-x1*z0
          const dx=Math.sign(x1-x0),dz=Math.sign(z1-z0)
          let x=x0,z=z0
          // All intersections of axis-aligned integer-cell edges occur at a
          // cell vertex. Repeated unit vertices detect self-crossing even
          // where long compressed collinear edges cross between explicit vertices.
          for(let step=0;step<length;step++){
            const id=vertexId(x,z),next=vertexId(x+dx,z+dz)
            const edge=Math.min(id,next)*2+(dx===0?1:0)
            if(visited.has(id)||allEdges.has(edge))return fail()
            visited.add(id);allEdges.add(edge)
            x+=dx;z+=dz
          }
        }
        // World X/Z outward ring CCW; holes clockwise. Signed area in native
        // integer cells avoids floating-point rounding error.
        if(ri===0?area2<=0:area2>=0)return fail()
        totalArea2+=area2;rings.push(ring)
      }
      polygons.push(rings)
    }
    if(vertices!==proof.vertices||holes!==proof.holes||edges!==proof.boundaryEdges||
       totalArea2!==2*proof.maskCells)return fail()
    result[kind]=polygons
  }
  if(!result.sea||!result.fresh)return fail()
  return result
}
