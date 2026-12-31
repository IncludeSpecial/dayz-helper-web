import { isPublicUsageLayer, publicUsageIds, type PublicUsageLayer } from './map-workspace'

type UsageId = typeof publicUsageIds[number]
// User-facing names denote category of the CE flag, not actual objects or areas.
const labels: Record<UsageId, string> = {
  Military: 'Военная', Police: 'Полиция', Medic: 'Медицина',
  Firefighter: 'Пожарная служба', Industrial: 'Промышленная', Farm: 'Фермерская',
  Coast: 'Побережье', Village: 'Деревня', Hunting: 'Охота', Lunapark: 'Луна-парк',
  ContaminatedArea: 'Загрязнение', Historical: 'Историческая',
}
export const ceUsageChoices = publicUsageIds.map(id => ({ id: `usage:${id}` as PublicUsageLayer, label: labels[id] + ' (' + id + ')' }))

export function ceUsageMaskUrl(value: unknown): string | undefined {
  return isPublicUsageLayer(value) ? '/maps/data/usage-v1/' + value.slice(6).toLowerCase() + '.png' : undefined
}
