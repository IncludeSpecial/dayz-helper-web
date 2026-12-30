export type PersonalMarker = { id: string; label: string; x: number; y: number }
export type MapExtent = { width: number; height: number }
export type PersonalMap = { extent: MapExtent; markers: PersonalMarker[] }

const defaultExtent = { width: 10000, height: 10000 }
export const blankMap = (): PersonalMap => ({ extent: { ...defaultExtent }, markers: [] })

const validNumber = (n: unknown): n is number => typeof n === 'number' && Number.isFinite(n)
export const validExtent = (n: unknown): n is number => validNumber(n) && n >= 1 && n <= 100000

export function parsePersonalMap(raw: string | null): PersonalMap {
  if (!raw) return blankMap()
  try {
    const value = JSON.parse(raw)
    const extent: MapExtent = {
      width: validExtent(value?.extent?.width) ? value.extent.width : defaultExtent.width,
      height: validExtent(value?.extent?.height) ? value.extent.height : defaultExtent.height,
    }
    const ids = new Set<string>()
    const markers: PersonalMarker[] = []
    if (Array.isArray(value?.markers)) {
      for (const mark of value.markers.slice(0, 1000)) {
        if (!mark || typeof mark.id !== 'string' || typeof mark.label !== 'string' || ids.has(mark.id)) continue
        if (!validNumber(mark.x) || !validNumber(mark.y) || mark.x < 0 || mark.y < 0 || mark.x > 100000 || mark.y > 100000) continue
        ids.add(mark.id)
        markers.push({ id: mark.id, label: mark.label.trim().slice(0, 80) || 'Метка', x: mark.x, y: mark.y })
      }
    }
    return { extent, markers }
  } catch {
    return blankMap()
  }
}

export function markerDistance(a: PersonalMarker, b: PersonalMarker) {
  return Math.hypot(a.x - b.x, a.y - b.y)
}
