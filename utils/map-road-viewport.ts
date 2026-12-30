// Counts approximate, independently traced pixel chains intersecting the actual
// map viewport. This is not a surveyed road network or a length measurement.
export type RoadViewportBounds = Readonly<{west:number; south:number; east:number; north:number}>
type Point = readonly [number,number]

function validBounds(b:RoadViewportBounds):boolean {
  return [b.west,b.south,b.east,b.north].every(Number.isFinite) &&
    b.west < b.east && b.south < b.north
}

// Liang–Barsky segment clipping. Endpoints outside the rectangle can still
// describe a crossing; a diagonal segment's bounding box alone is insufficient.
export function roadSegmentIntersectsViewport(a:Point,b:Point,view:RoadViewportBounds):boolean {
  if(!validBounds(view)||!a.every(Number.isFinite)||!b.every(Number.isFinite))return false
  const dx=b[0]-a[0],dz=b[1]-a[1]
  if(!Number.isFinite(dx)||!Number.isFinite(dz)||(dx===0&&dz===0))return false
  let enter=0,exit=1
  for(const [p,q] of [[-dx,a[0]-view.west],[dx,view.east-a[0]],[-dz,a[1]-view.south],[dz,view.north-a[1]]] as const){
    if(p===0){if(q<0)return false;continue}
    const t=q/p
    if(p<0)enter=Math.max(enter,t)
    else exit=Math.min(exit,t)
    if(enter>exit)return false
  }
  return true
}

export function visibleRoadChainCount(chains:ReadonlyArray<ReadonlyArray<Point>>,view:RoadViewportBounds):number|null {
  if(!validBounds(view))return null
  let count=0
  for(const chain of chains){
    for(let i=1;i<chain.length;i++){
      if(roadSegmentIntersectsViewport(chain[i-1]!,chain[i]!,view)){
        count++
        break
      }
    }
  }
  return count
}
