export type RoutePoint = { x: number; z: number }
export type SavedRoute = { id: string; name: string; points: RoutePoint[] }
export type RouteDraft = { id: string | null; name: string; points: RoutePoint[] }
export type RouteWorkspace = { routes: SavedRoute[]; draft: RouteDraft }
export const maxRoutePoints = 200
export const maxSavedRoutes = 50
export const blankRoutes = (): RouteWorkspace => ({ routes: [], draft: { id: null, name: '', points: [] } })
export const routeDistance = (points: RoutePoint[]): number => points.slice(1).reduce((sum, p, i) => sum + Math.hypot(p.x - points[i].x, p.z - points[i].z), 0)
export const routePointValid = (p: unknown, size: number): p is RoutePoint => {
  const point = p as RoutePoint | null
  return !!point && typeof point.x === 'number' && typeof point.z === 'number' && Number.isFinite(point.x) && Number.isFinite(point.z) && point.x >= 0 && point.z >= 0 && point.x <= size && point.z <= size
}
export function parseRoutes(raw: string | null, size: number): RouteWorkspace {
  const blank = blankRoutes()
  if (!raw) return blank
  try {
    const value = JSON.parse(raw)
    const validPoints = (points: unknown): points is RoutePoint[] => Array.isArray(points) && points.length <= maxRoutePoints && points.every(p => routePointValid(p, size))
    const ids = new Set<string>()
    if (Array.isArray(value.routes)) for (const route of value.routes.slice(0, maxSavedRoutes)) {
      if (!route || typeof route.id !== 'string' || !route.id || ids.has(route.id) || typeof route.name !== 'string' || !route.name.trim() || !validPoints(route.points) || route.points.length < 2) continue
      ids.add(route.id)
      blank.routes.push({ id: route.id, name: route.name.trim().slice(0,80), points: route.points.map(({x,z}: RoutePoint) => ({x,z})) })
    }
    const draft = value.draft
    if (draft && typeof draft.name === 'string' && validPoints(draft.points)) blank.draft = { id: ids.has(draft.id) ? draft.id : null, name: draft.name.slice(0,80), points: draft.points.map(({x,z}: RoutePoint) => ({x,z})) }
    return blank
  } catch { return blank }
}
export function moveRoutePoint(points: RoutePoint[], index: number, direction: -1 | 1): RoutePoint[] {
  const copy = [...points], target = index + direction
  if (!Number.isInteger(index) || index < 0 || target < 0 || index >= copy.length || target >= copy.length) return copy
  ;[copy[index], copy[target]] = [copy[target], copy[index]]
  return copy
}
