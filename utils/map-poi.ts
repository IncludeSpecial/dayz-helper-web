/** Unmodified CC0 Maki pictograms; see public/maps/icons/NOTICE.txt. */
const iconNames: Record<string, string> = {
  water: 'drinking-water', 'water-infra': 'watermill', landmark: 'monument', medic: 'hospital', police: 'police', military: 'castle',
  firefighter: 'fire-station', hunting: 'park', industrial: 'industry', farm: 'farm',
  town: 'town', village: 'village', coast: 'harbor', office: 'commercial', school: 'school',
  underground: 'entrance', special: 'star', wreck: 'road-accident', vehicles: 'car',
  events: 'heliport', fresh: 'marker-stroked', hop: 'airport', travel: 'barrier',
  'animal-predator': 'zoo', 'animal-game': 'park-alt1', 'animal-domestic': 'animal-shelter',
  'animal-ambient': 'dog-park', historical: 'monument', prison: 'prison',
  contamination: 'danger', 'contamination-event': 'caution', fuel: 'fuel',
}
export const poiIcon = (category: string) => '/maps/icons/' + (iconNames[category] ?? 'building') + '.svg'

const actionCategories = new Set(['events', 'contamination', 'contamination-event', 'fresh', 'hop', 'travel'])
const builtCategories = new Set(['military', 'industrial', 'farm', 'town', 'village', 'office', 'school', 'prison', 'underground', 'historical'])
export function poiShape(category: string) {
  return actionCategories.has(category) ? 'event' : builtCategories.has(category) ? 'square' : 'round'
}

export function validPoiColor(value: string) { return /^#[0-9a-f]{6}$/i.test(value) ? value : '#d1d6c6' }
