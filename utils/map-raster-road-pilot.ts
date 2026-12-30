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

// v2 has a distinct URL so an old cached app continues to validate v1.
// First 8 features preserve v1, additional independently reviewed strips
// may scan columns as well as rows. These expected lengths and bounds are
// shape/provenance checks, not a cryptographic proof of pixel colour.
const v2Strips=[
 {name:'north',axis:'row',bounds:[1600,800,1870,1300],start:800,end:1049,lengths:[250]},
 {name:'benchmark',axis:'row',bounds:[1600,800,1870,1300],start:1050,end:1299,lengths:[30,82,20,9,18,21,56]},
 {name:'east-far-north',axis:'row',bounds:[1720,568,1820,660],start:580,end:649,lengths:[70]},
 {name:'east-south',axis:'row',bounds:[1730,1290,1830,1520],start:1300,end:1510,lengths:[211]},
 {name:'southeast-curve',axis:'column',bounds:[1615,1490,1800,1594],start:1635,end:1770,lengths:[117,13]},
 {name:'southwest-coast',axis:'column',bounds:[290,1730,450,1795],start:303,end:440,lengths:[134]},
 {name:'south-coast',axis:'column',bounds:[565,1685,755,1800],start:580,end:740,lengths:[90,64]},
 {name:'north-arterial-west',axis:'column',bounds:[485,285,740,380],start:500,end:730,lengths:[6,16,12,22,22,18,71,19,6]},
 {name:'north-arterial',axis:'column',bounds:[725,335,1005,380],start:740,end:990,lengths:[9,22,21,18,6,8,18,28,7,23,8,15]},
] as const
const v2Expected=v2Strips.flatMap(strip=>strip.lengths.map(length=>({strip,length})))
const V2_POINTS=1560
const MASK_SHA={sea:'fda112cb3025b848aafcafb9e2d66164dd04cad9de146812ad8aaf58a5368577',fresh:'bfd7d35f8e54951a30276c1d2469ff80c9f727d064c9a52cace2c2b5f61cfa0f'}
export function parseRasterRoadPilotV2(value:unknown):RasterRoadPilot {
  if(!record(value)||value.type!=='FeatureCollection'||!record(value.metadata)||!Array.isArray(value.features)||value.features.length!==v2Expected.length)return fail()
  const m=value.metadata
  if(m.schema!=='dayz-ce-raster-road-pilot-v2'||m.region!=='chernarus'||m.revision!==REV||m.license!=='ADPL-SA'||
     m.sourceGitBlobSha1!==BLOB||m.sourceSha256!==SHA||m.sourcePixels!==2048||m.worldSize!==15360||
     m.sourceResolutionM!==7.5||m.sourcePixelCount!==V2_POINTS||m.spanCount!==v2Expected.length||
     m.originalSpanCount!==8||m.originalPixelCount!==486||!record(m.reviewedStrips)||Object.keys(m.reviewedStrips).length!==v2Strips.length||
     !record(m.waterMaskSha256)||m.waterMaskSha256.sea!==MASK_SHA.sea||m.waterMaskSha256.fresh!==MASK_SHA.fresh)return fail()
  for(const strip of v2Strips){
    const entry=m.reviewedStrips[strip.name]
    if(!record(entry)||entry.scanAxis!==strip.axis||JSON.stringify(entry.cropPixelBounds)!==JSON.stringify(strip.bounds))return fail()
  }
  const result:RasterRoadPilot=[], seenPixels=new Set<number>(), lastScan=new Map<string,number>()
  for(let i=0;i<value.features.length;i++){
    const f=value.features[i],{strip,length}=v2Expected[i]
    if(!record(f)||f.type!=='Feature'||!record(f.properties)||!record(f.geometry)||f.geometry.type!=='LineString')return fail()
    const p=f.properties,g=f.geometry
    if(p.id!==`pilot-${i+1}`||p.kind!=='raster-traced-visible-road-band'||p.approximate!==true||
       p.sourceResolutionM!==7.5||p.reviewedStrip!==strip.name||
       !Array.isArray(p.sourcePixels)||!Array.isArray(g.coordinates)||
       p.sourcePixels.length!==length||g.coordinates.length!==length)return fail()
    const line:RasterRoadPoint[]=[]
    let previous:RasterRoadPoint|undefined
    const [left,top,right,bottom]=strip.bounds, axis=strip.axis==='row'?1:0
    for(let j=0;j<p.sourcePixels.length;j++){
      const pixel=p.sourcePixels[j],world=g.coordinates[j]
      if(!Array.isArray(pixel)||pixel.length!==2||!pixel.every(Number.isInteger)||!Array.isArray(world)||world.length!==2)return fail()
      const [x,y]=pixel as RasterRoadPoint, scan=pixel[axis],key=y*2048+x
      if(x<left||x>=right||y<top||y>=bottom||scan<strip.start||scan>strip.end||seenPixels.has(key)||scan<=(lastScan.get(strip.name)??-1)||
          (previous&&(scan!==previous[axis]+1||Math.abs(pixel[1-axis]-previous[1-axis])>1))||
          world[0]!==7.5*(x+.5)||world[1]!==15360-7.5*(y+.5))return fail()
      seenPixels.add(key);lastScan.set(strip.name,scan);previous=[x,y];line.push([world[0],world[1]])
    }
    result.push(line)
  }
  if(seenPixels.size!==V2_POINTS)return fail()
  return result
}
