import { mapBearingDegrees } from './map-quick-search.ts'

export type RoutePoint = { x: number; z: number }
export type SavedRoute = { id: string; name: string; points: RoutePoint[] }
export type RouteDraft = { id: string | null; name: string; points: RoutePoint[] }
export type RouteWorkspace = { routes: SavedRoute[]; draft: RouteDraft }
export const maxRoutePoints = 200
export const maxSavedRoutes = 50
export const blankRoutes = (): RouteWorkspace => ({ routes: [], draft: { id: null, name: '', points: [] } })
export const routeDistance = (points: RoutePoint[]): number => points.slice(1).reduce((sum, p, i) => sum + Math.hypot(p.x - points[i].x, p.z - points[i].z), 0)
/** One leg per pair of consecutive user-selected points, preserving order.
 * Distances are straight X/Z distances; bearings reference north of the map,
 * never a road, player heading, magnetic compass or game GPS. */
export function routeLegs(points: readonly RoutePoint[]): {distance:number; bearing:number|null}[] {
  return points.slice(1).map((point,index)=>{
    const previous=points[index]
    return {distance:Math.hypot(point.x-previous.x,point.z-previous.z),bearing:mapBearingDegrees(previous,point)}
  })
}
/** Display-only distance, with the same rounding used by route legs. */
function routeDistanceLabel(value: number): string {
  if (value > 0 && value < 1) return '<1 м'
  return value >= 1000 ? (value / 1000).toLocaleString('ru-RU', { maximumFractionDigits: 2 }) + ' км' : Math.round(value).toLocaleString('ru-RU') + ' м'
}
export function formatRouteLeg(leg: ReturnType<typeof routeLegs>[number]): string {
  return `${routeDistanceLabel(leg.distance)} от предыдущей по прямой · ${leg.bearing === null ? 'нет направления' : `${leg.bearing}° от севера карты`}`
}
/** A local, human-readable snapshot of the current draft. No IDs, saved-list
 * contents, links, game compass reading or inferred roads are added. Quoting
 * the name makes an imported multiline name unambiguously one header field. */
export function routeDraftText(regionLabel: string, draft: Pick<RouteDraft,'name'|'points'>): string {
  const legs = routeLegs(draft.points)
  return [
    'DayZ Helper — текущий черновик маршрута',
    'Регион: ' + regionLabel,
    'Название: ' + (draft.name.trim() ? JSON.stringify(draft.name) : 'без названия'),
    'Точек: ' + draft.points.length + ' · Общая длина по прямым отрезкам: ' + routeDistanceLabel(routeDistance(draft.points)),
    'Направления от предыдущей точки по часовой стрелке от севера карты; не показания компаса игрока. Не маршрут по дорогам.',
    ...draft.points.map((point,index)=>`${index+1}. X ${point.x} · Z ${point.z} — ${index ? formatRouteLeg(legs[index-1]) : 'Начало'}`),
  ].join('\n')
}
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

export type RouteBackup = Pick<SavedRoute,'name'|'points'>
export const routeFileLimit = 1024 * 1024
export function encodeRouteFile(region: string, routes: SavedRoute[]): string {
  return JSON.stringify({format:'dayz-helper-routes',version:1,region,routes:routes.map(({name,points})=>({name,points:points.map(({x,z})=>({x,z}))}))})
}
export function decodeRouteFile(raw: string, region: string, size: number): RouteBackup[] {
  if (new TextEncoder().encode(raw).byteLength > routeFileLimit) throw new Error('Файл маршрутов превышает 1 МБ.')
  let parsed
  try { parsed = JSON.parse(raw) } catch { throw new Error('Файл маршрутов не является корректным JSON.') }
  if (!parsed || parsed.format !== 'dayz-helper-routes' || parsed.version !== 1 || !Array.isArray(parsed.routes) || parsed.routes.length > maxSavedRoutes) throw new Error('Нужен файл маршрутов DayZ Helper версии 1 (до 50 маршрутов).')
  if (parsed.region !== region) throw new Error('Файл маршрутов для другого региона. Выберите соответствующую карту.')
  return parsed.routes.map((route: unknown) => {
    const item = route as RouteBackup | null
    if (!item || typeof item.name !== 'string' || !item.name.trim() || item.name.length > 80 || !Array.isArray(item.points) || item.points.length < 2 || item.points.length > maxRoutePoints || !item.points.every(p=>routePointValid(p,size))) throw new Error('В файле есть маршрут с неверным названием или координатами (2–200 точек).')
    return {name:item.name.trim(),points:item.points.map(({x,z})=>({x,z}))}
  })
}
export function planRouteImport(existing: SavedRoute[], incoming: RouteBackup[]) {
  const key = (route: RouteBackup) => JSON.stringify([route.name.trim(),route.points.map(p=>[p.x,p.z])])
  const keys = new Set(existing.map(key))
  const additions: RouteBackup[] = []
  for (const route of incoming) {
    const k = key(route)
    if (keys.has(k)) continue
    keys.add(k)
    additions.push(route)
  }
  return {additions,duplicates:incoming.length-additions.length,overLimit:existing.length+additions.length>maxSavedRoutes}
}
export function mergeRouteImport(existing: SavedRoute[], incoming: RouteBackup[], nextId: ()=>string): SavedRoute[] {
  const plan=planRouteImport(existing,incoming)
  if (plan.overLimit) throw new Error('Импорт превысит предел в 50 сохранённых маршрутов. Список не изменён.')
  const ids=new Set(existing.map(r=>r.id))
  const added=plan.additions.map(route=>{
    let id=''
    for (let attempt=0;attempt<10;attempt++) {
      const proposed=nextId()
      if (proposed && !ids.has(proposed)) {id=proposed;break}
    }
    if (!id) throw new Error('Не удалось создать уникальный идентификатор маршрута. Список не изменён.')
    ids.add(id)
    return {id,name:route.name,points:route.points.map(p=>({...p}))}
  })
  return [...existing,...added]
}
