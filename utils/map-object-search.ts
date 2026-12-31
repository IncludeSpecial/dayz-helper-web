/** Ranking for the already loaded complete regional CE index. No side effects or IO. */
export type SearchableMapPoint = {
  x: number; z: number; category: string; label: string
  displayLabel?: string; eventGroup?: string; detail?: string
}
export type ObjectMatch<P> = { point: P; sourceIndex: number; rank: number }
export type ObjectHit<P> = ObjectMatch<P> & { distance: number }

const normalize = (text: string) => text.trim().toLocaleLowerCase('ru-RU')
function matchQuality(raw: string | undefined, query: string): number {
  const value = typeof raw === 'string' ? normalize(raw) : ''
  if (value === query) return 0
  if (value.startsWith(query)) return 1
  if (value.includes(query)) return 2
  return 3
}

/** Retain the five original search fields; prefer exact, then prefix, then substring.
 * At equal quality a concrete object label/identifier beats a generic category. */
export function findObjectMatches<P extends SearchableMapPoint>(points: readonly P[], query: string, categoryLabels: ReadonlyMap<string, string>): ObjectMatch<P>[] {
  const q = normalize(query)
  if (q.length < 2) return []
  const matches: ObjectMatch<P>[] = []
  const categoryRanks = new Map<string, number>()
  for (const [id,label] of categoryLabels) categoryRanks.set(id,matchQuality(label,q)*2+1)
  for (let sourceIndex=0; sourceIndex<points.length; sourceIndex++) {
    const point = points[sourceIndex]!
    const specificRank = Math.min(matchQuality(point.label,q),matchQuality(point.displayLabel,q),matchQuality(point.eventGroup,q),matchQuality(point.detail,q))*2
    const rank = Math.min(specificRank,categoryRanks.get(point.category)??7)
    if (rank<6) matches.push({point,sourceIndex,rank})
  }
  return matches
}

/** Re-ranking only computes distances, not text matches, when the camera moves.
 * Source order breaks ties deterministically for equal rank and distance. */
export function rankObjectMatches<P extends SearchableMapPoint>(matches: readonly ObjectMatch<P>[], center: {x:number; z:number}, limit=35): ObjectHit<P>[] {
  return matches.map(match=>({...match,distance:Math.hypot(match.point.x-center.x,match.point.z-center.z)}))
    .sort((a,b)=>a.rank-b.rank || a.distance-b.distance || a.sourceIndex-b.sourceIndex)
    .slice(0,limit)
}
