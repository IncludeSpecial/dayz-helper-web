import { maxRoutePoints } from './map-routes.ts'

export const coordinateInputLimit = 256
export const isSingleCoordinateLine = (text: string): boolean =>
  text.length <= coordinateInputLimit && !/[\r\n\v\f\u0085\u2028\u2029]/.test(text)

// Labelled forms use the dotted (possibly scientific) form emitted by JS
// numbers in routeDraftText. No implicit comma conversion or prose search.
const coordinate = '(?:0|[1-9]\\d*)(?:\\.\\d+)?(?:e[+-]?\\d+)?'
const labelled = `X (${coordinate}) · Z (${coordinate})`
const segment = new RegExp(`^${labelled}$`)
const waypoint = new RegExp(`^([1-9]\\d{0,2})\\. ${labelled} — (.+)$`)

// Match only the vocabulary produced by formatRouteLeg. A rounded 999.9m
// leg is displayed as 1 000 м; kilometre fractions use the decimal comma.
// Direction is map-relative; the suffix is never used to infer coordinates.
const legDistance = '(?:<1 м|[1-9]\\d{0,2} м|1[\\u00a0\\u202f]000 м|[1-9]\\d?(?:,\\d{0,1}[1-9])? км)'
const bearing = '(?:[0-9]|[1-9][0-9]|[12][0-9]{2}|3[0-5][0-9])'
const leg = new RegExp(`^${legDistance} от предыдущей по прямой · ${bearing}° от севера карты$`)

function validWaypointSuffix(index: number, suffix: string): boolean {
  if (index === 1) return suffix === 'Начало'
  return index <= maxRoutePoints && (suffix === '0 м от предыдущей по прямой · нет направления' || leg.test(suffix))
}

function readLabelledNumber(text: string): number {
  const value = Number(text)
  // Exponents are only the canonical representation emitted by Number:
  // do not silently underflow labelled 1e-9999 into a real point at zero.
  return text.includes('e') && String(value) !== text ? NaN : value
}

export type CoordinateInputPoint = { x: number; z: number }

/** Parse one explicitly entered point in the current terrain, not a route,
 * GPS grid or region name. Preserve the legacy bare two-number separators
 * and Number conversion, including the comma separator (not decimal comma).
 */
export function parseCoordinateInput(raw: string, size: number): CoordinateInputPoint | null {
  if (!isSingleCoordinateLine(raw) || !Number.isFinite(size) || size <= 0) return null
  const text = raw.trim()
  const exact = segment.exec(text)
  const point = exact ? null : waypoint.exec(text)
  let values: number[]
  if (exact) values = [readLabelledNumber(exact[1]), readLabelledNumber(exact[2])]
  else if (point) {
    if (!validWaypointSuffix(Number(point[1]), point[4])) return null
    values = [readLabelledNumber(point[2]), readLabelledNumber(point[3])]
  } else values = text.split(/[\s,;]+/).filter(Boolean).map(Number)
  if (values.length !== 2 || !values.every(value => Number.isFinite(value) && value >= 0 && value <= size)) return null
  return { x: values[0], z: values[1] }
}
