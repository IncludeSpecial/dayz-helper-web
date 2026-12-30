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

// v3 adds independent, manually reviewed strips only; preserve strict v1/v2 parsers
// and keep both earlier asset URLs available to cached clients.
const v3Strips=[
 {"name":"west-edge-coast","axis":"column","bounds":[0,1770,145,1840],"start":10,"end":124,"lengths":[21,40],"profile":"standard"},
 {"name":"west-coastal-arc","axis":"column","bounds":[142,1718,299,1765],"start":148,"end":290,"lengths":[14,17,8,18,17,18],"profile":"standard"},
 {"name":"southeast-harbor-approach","axis":"column","bounds":[1490,1565,1635,1625],"start":1500,"end":1630,"lengths":[26,7,87,8],"profile":"standard"},
 {"name":"southeast-coast-steep","axis":"row","bounds":[1435,1605,1510,1710],"start":1613,"end":1700,"lengths":[10,7,29],"profile":"standard"},
 {"name":"northern-inland-approach","axis":"column","bounds":[1098,265,1240,357],"start":1110,"end":1230,"lengths":[22,8,46],"profile":"dim-reviewed-inland"},
 {"name":"western-inland-diagonal","axis":"column","bounds":[245,410,375,520],"start":250,"end":370,"lengths":[33,40,6],"profile":"standard"},
 {"name":"south-city-bypass","axis":"column","bounds":[875,1605,1128,1655],"start":885,"end":1120,"lengths":[19,8,8,13,16,24,92],"profile":"standard"},
 {"name":"north-city-south-road","axis":"column","bounds":[1300,380,1458,425],"start":1310,"end":1450,"lengths":[16,26,23],"profile":"dim-reviewed-inland"},
 {"name":"central-road-west","axis":"column","bounds":[957,1015,1118,1135],"start":970,"end":1110,"lengths":[6,30],"profile":"dim-reviewed-inland"},
 {"name":"west-edge-steep","axis":"row","bounds":[119,1724,151,1781],"start":1732,"end":1774,"lengths":[10],"profile":"standard"},
 {"name":"west-coast-gap","axis":"column","bounds":[437,1690,585,1755],"start":442,"end":579,"lengths":[6],"profile":"standard"},
 {"name":"south-bay-east","axis":"row","bounds":[1105,1650,1180,1748],"start":1658,"end":1740,"lengths":[6,15],"profile":"standard"},
 {"name":"south-bay-slope","axis":"column","bounds":[1166,1734,1288,1786],"start":1171,"end":1280,"lengths":[22,21,21],"profile":"standard"},
 {"name":"central-road-lower","axis":"column","bounds":[1118,1130,1203,1203],"start":1125,"end":1195,"lengths":[19],"profile":"dim-reviewed-inland"},
] as const
const v3Expected=v3Strips.flatMap(strip=>strip.lengths.map(length=>({strip,length})))
const V3_POINTS=2443
const V2_SHA='582dbbb1bea2a4ea0e18fd418106cb59b090d79430e5783d59ecc8c302ef0ff8'
const dimThresholds={grayScoreMin:42,sideContrastMin:9,meanRgbMin:63,channelSpreadMax:35,maxColumnStep:1,minRun:6}
export function parseRasterRoadPilotV3(value:unknown):RasterRoadPilot {
  if(!record(value)||value.type!=='FeatureCollection'||!record(value.metadata)||!Array.isArray(value.features)||value.features.length!==v2Expected.length+v3Expected.length)return fail()
  const m=value.metadata
  if(m.schema!=='dayz-ce-raster-road-pilot-v3'||m.sourcePixelCount!==V3_POINTS||m.spanCount!==value.features.length||m.baselineV2Sha256!==V2_SHA||
     m.baselineV2SpanCount!==v2Expected.length||m.baselineV2PixelCount!==V2_POINTS||!record(m.reviewedStrips)||Object.keys(m.reviewedStrips).length!==v2Strips.length+v3Strips.length||
     JSON.stringify(m.dimInlandThresholds)!==JSON.stringify(dimThresholds))return fail()
  const reviewed=m.reviewedStrips
  // Validate preserved prefix with the existing v2 strict parser (including all
  // source/region/world/water provenance and source pixel/coordinate checks).
  const result=parseRasterRoadPilotV2({type:'FeatureCollection',metadata:{...m,schema:'dayz-ce-raster-road-pilot-v2',spanCount:v2Expected.length,sourcePixelCount:V2_POINTS,
    reviewedStrips:Object.fromEntries(v2Strips.map(strip=>[strip.name,reviewed[strip.name]]))},features:value.features.slice(0,v2Expected.length)})
  const seenPixels=new Set<number>(result.flatMap(line=>line.map(([x,z])=>( (15360-z)/7.5-.5)*2048+x/7.5-.5)))
  for(const strip of v3Strips){
    const entry=reviewed[strip.name]
    if(!record(entry)||entry.scanAxis!==strip.axis||entry.contrastProfile!==strip.profile||JSON.stringify(entry.cropPixelBounds)!==JSON.stringify(strip.bounds))return fail()
  }
  const lastScan=new Map<string,number>()
  for(let i=0;i<v3Expected.length;i++){
    const f=value.features[v2Expected.length+i],{strip,length}=v3Expected[i]
    if(!record(f)||f.type!=='Feature'||!record(f.properties)||!record(f.geometry)||f.geometry.type!=='LineString')return fail()
    const p=f.properties,g=f.geometry
    if(p.id!==`pilot-${v2Expected.length+i+1}`||p.kind!=='raster-traced-visible-road-band'||p.approximate!==true||p.sourceResolutionM!==7.5||p.reviewedStrip!==strip.name||
       !Array.isArray(p.sourcePixels)||!Array.isArray(g.coordinates)||p.sourcePixels.length!==length||g.coordinates.length!==length)return fail()
    const line:RasterRoadPoint[]=[];let previous:RasterRoadPoint|undefined
    const [left,top,right,bottom]=strip.bounds,axis=strip.axis==='row'?1:0
    for(let j=0;j<p.sourcePixels.length;j++){
      const pixel=p.sourcePixels[j],world=g.coordinates[j]
      if(!Array.isArray(pixel)||pixel.length!==2||!pixel.every(Number.isInteger)||!Array.isArray(world)||world.length!==2)return fail()
      const [x,y]=pixel as RasterRoadPoint,scan=pixel[axis],key=y*2048+x
      if(x<left||x>=right||y<top||y>=bottom||scan<strip.start||scan>strip.end||seenPixels.has(key)||scan<=(lastScan.get(strip.name)??-1)||
         (previous&&(scan!==previous[axis]+1||Math.abs(pixel[1-axis]-previous[1-axis])>1))||world[0]!==7.5*(x+.5)||world[1]!==15360-7.5*(y+.5))return fail()
      seenPixels.add(key);lastScan.set(strip.name,scan);previous=[x,y];line.push([world[0],world[1]])
    }
    result.push(line)
  }
  if(seenPixels.size!==V3_POINTS)return fail()
  return result
}
