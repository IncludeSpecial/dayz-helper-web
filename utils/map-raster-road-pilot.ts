// Optional, limited raster interpretation; not the surveyed road network.
// Coordinates remain game [x,z], exactly the centres of original 7.5 m pixels.
export type RasterRoadPoint = [number, number]
export type RasterRoadPilot = RasterRoadPoint[][]
const record=(v:unknown):v is Record<string,unknown>=>!!v&&typeof v==='object'&&!Array.isArray(v)
const fail=():never=>{throw new Error('Invalid Chernarus raster road pilot')}
const lengths=[250,30,82,20,9,18,21,56]
const REV='7d5a0298ed1382d36e1d95c86f4b88b981961a5f'
const BLOB='2baabefadd19f3604dd4a02ee219e12df913222d'
const SHA='803d15eb0204c3d0db66fee8342a7d5e12e302139d429c2e72cefa31ca5ef067'
export function parseRasterRoadPilot(value:unknown):RasterRoadPilot {
  if(!record(value)||value.type!=='FeatureCollection'||!record(value.metadata)||!Array.isArray(value.features)||value.features.length!==lengths.length)return fail()
  const m=value.metadata
  if(m.schema!=='dayz-ce-raster-road-pilot-v1'||m.region!=='chernarus'||m.revision!==REV||m.license!=='ADPL-SA'||
     m.sourceGitBlobSha1!==BLOB||m.sourceSha256!==SHA||m.sourcePixels!==2048||m.worldSize!==15360||
     m.sourceResolutionM!==7.5||m.sourcePixelCount!==486||m.spanCount!==8||
     JSON.stringify(m.cropPixelBounds)!=='[1600,800,1870,1300]')return fail()
  const result:RasterRoadPilot=[], seenRows=new Set<number>()
  for(let i=0;i<value.features.length;i++){
    const f=value.features[i]
    if(!record(f)||f.type!=='Feature'||!record(f.properties)||!record(f.geometry)||f.geometry.type!=='LineString')return fail()
    const p=f.properties,g=f.geometry
    if(p.id!==`pilot-${i+1}`||p.kind!=='raster-traced-visible-road-band'||p.approximate!==true||
       p.sourceResolutionM!==7.5||p.reviewedStrip!==(i===0?'north':'benchmark')||
       !Array.isArray(p.sourcePixels)||!Array.isArray(g.coordinates)||
       p.sourcePixels.length!==lengths[i]||g.coordinates.length!==lengths[i])return fail()
    const line:RasterRoadPoint[]=[]
    let previous:RasterRoadPoint|undefined
    for(let j=0;j<p.sourcePixels.length;j++){
      const pixel=p.sourcePixels[j],world=g.coordinates[j]
      if(!Array.isArray(pixel)||pixel.length!==2||!pixel.every(Number.isInteger)||!Array.isArray(world)||world.length!==2)return fail()
      const [x,y]=pixel as RasterRoadPoint
      const minY=i===0?800:1050,maxY=i===0?1049:1299
      if(x<1600||x>=1870||y<minY||y>maxY||seenRows.has(y)||
          (previous&&(y!==previous[1]+1||Math.abs(x-previous[0])>1))||
          world[0]!==7.5*(x+.5)||world[1]!==15360-7.5*(y+.5))return fail()
      seenRows.add(y);previous=[x,y];line.push([world[0],world[1]])
    }
    result.push(line)
  }
  if(seenRows.size!==486)return fail()
  return result
}
