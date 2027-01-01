/** Exact concrete ingredient classes with a positive target stock and
 * potential Usage categories in all four shipped vanilla CE item tables.
 * This is a conservative navigation allowlist, not a spawn guarantee.
 * Do not infer inherited classes or locations from recipe classes.
 */
export const ingredientCeRevision = '7d5a0298ed1382d36e1d95c86f4b88b981961a5f'
export const ingredientCeClasses = [
  'BakedBeansCan', 'BurlapSack', 'CanOpener', 'GreenBellPepper', 'Hacksaw',
  'HandSaw', 'KitchenKnife', 'LeatherSewingKit', 'PeachesCan', 'PotatoSeed',
  'Rope', 'SardinesCan', 'SewingKit', 'SpaghettiCan', 'TacticalBaconCan',
  'TireRepairKit', 'Tomato', 'Zucchini',
] as const
const regions = ['chernarus', 'livonia', 'sakhal', 'nasdara'] as const
type IngredientCeRegion = typeof regions[number]
type IngredientCeClass = typeof ingredientCeClasses[number]
export type IngredientCeLookup = { region: IngredientCeRegion; className: IngredientCeClass }

export const isIngredientCeClass = (value: unknown): value is IngredientCeClass =>
  typeof value === 'string' && (ingredientCeClasses as readonly string[]).includes(value)
export const isIngredientCeRegion = (value: unknown): value is IngredientCeRegion =>
  typeof value === 'string' && (regions as readonly string[]).includes(value)

export function ingredientCeHref(className: unknown, region: unknown): string | null {
  if (!isIngredientCeClass(className) || !isIngredientCeRegion(region)) return null
  return '/map?' + new URLSearchParams({ region, ingredient: className }).toString()
}

export function parseIngredientCeLookup(params: URLSearchParams): IngredientCeLookup | null {
  const regions = params.getAll('region'), ingredients = params.getAll('ingredient')
  // An ingredient link is distinct from a public camera/presentation link.
  if (regions.length !== 1 || ingredients.length !== 1 ||
      ['mode', 'x', 'z', 'zoom', 'layers'].some(key => params.has(key))) return null
  const region = regions[0], className = ingredients[0]
  if (!isIngredientCeClass(className) || !isIngredientCeRegion(region)) return null
  return { region, className }
}

type IngredientCeItem = { id: string; nominal: number; min: number; category?: string; usages: string[]; values: string[]; tags: string[]; candidateCategories: string[] }
const stringArray = (value: unknown): value is string[] => Array.isArray(value) && value.every(entry => typeof entry === 'string')

export function findExactIngredientCeItem<T extends IngredientCeItem>(
  table: { revision: unknown; items: readonly T[] }, className: unknown,
): T | null {
  if (!isIngredientCeClass(className) || table.revision !== ingredientCeRevision || !Array.isArray(table.items)) return null
  const matches = table.items.filter(item => item?.id === className)
  const item = matches[0]
  return matches.length === 1 && item && Number.isFinite(item.nominal) && item.nominal > 0 &&
    Number.isFinite(item.min) && item.min >= 0 &&
    (item.category === undefined || typeof item.category === 'string') &&
    stringArray(item.usages) && stringArray(item.values) && stringArray(item.tags) &&
    stringArray(item.candidateCategories) && item.candidateCategories.length > 0 ? item : null
}
