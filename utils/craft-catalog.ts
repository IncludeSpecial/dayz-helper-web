export const craftCategories = {
  food: 'Еда и напитки',
  medical: 'Игровая медицина',
  equipment: 'Экипировка',
  repair: 'Ремонт',
  tools: 'Бытовые предметы',
} as const
export type CraftCategory = keyof typeof craftCategories
export type CraftRecipe = {
  id: string; title: string; category: CraftCategory
  ingredients: Array<{ classes: string[]; label: string }>
  results: Array<{ className: string; label: string }>
  notes: string[]; sourcePath: string; sourceUrl: string
}
export type CraftCatalog = {
  schema: 'dayz-craft-recipes-v1'; gameBuild: string; scriptRevision: string | number
  sourceRevision: string; sourceDate: string; sourceUrl: string; registrationUrl?: string; license: string; licenseUrl: string; attribution: string
  recipes: CraftRecipe[]
}
const isRecord = (value: unknown): value is Record<string, unknown> => !!value && typeof value === 'object' && !Array.isArray(value)
const text = (value: unknown): value is string => typeof value === 'string' && value.trim().length > 0
const className = (value: unknown): value is string => typeof value === 'string' && /^[a-zA-Z0-9_]+$/.test(value)
const baseUrl = 'https://github.com/BohemiaInteractive/DayZ-Script-Diff'
const fail = (): never => { throw new Error('Invalid DayZ recipe data') }
export function parseCraftCatalog(raw: unknown): CraftCatalog {
  if (!isRecord(raw) || raw.schema !== 'dayz-craft-recipes-v1' || !text(raw.gameBuild) ||
    !(text(raw.scriptRevision) || Number.isSafeInteger(raw.scriptRevision)) ||
    !text(raw.sourceRevision) || !/^[0-9a-f]{40}$/i.test(raw.sourceRevision) ||
    !text(raw.sourceDate) || !text(raw.sourceUrl) || !raw.sourceUrl.startsWith(baseUrl + '/') ||
    !text(raw.license) || !text(raw.licenseUrl) || !raw.licenseUrl.startsWith('https://') ||
    !text(raw.attribution) || !Array.isArray(raw.recipes) || !raw.recipes.length) return fail()
  const registrationUrl = raw.registrationUrl
  if (registrationUrl !== undefined && (!text(registrationUrl) || !registrationUrl.startsWith(baseUrl + '/blob/' + raw.sourceRevision + '/') || !registrationUrl.endsWith('/pluginrecipesmanagerbase.c'))) return fail()
  const seen = new Set<string>()
  const recipes: CraftRecipe[] = []
  for (const recipe of raw.recipes) {
    if (!isRecord(recipe) || !(text(recipe.id) && /^[a-zA-Z0-9_-]+$/.test(recipe.id)) || seen.has(recipe.id) || !text(recipe.title) ||
      !text(recipe.category) || !Object.hasOwn(craftCategories, recipe.category) || !Array.isArray(recipe.ingredients) || !recipe.ingredients.length ||
      !Array.isArray(recipe.results) || !Array.isArray(recipe.notes) || !recipe.notes.every(text) ||
      !text(recipe.sourcePath) || recipe.sourcePath.includes('..') || !recipe.sourcePath.endsWith('.c') ||
      recipe.sourceUrl !== baseUrl + '/blob/' + raw.sourceRevision + '/' + recipe.sourcePath) return fail()
    const ingredients: CraftRecipe['ingredients'] = [], results: CraftRecipe['results'] = []
    for (const item of recipe.ingredients) {
      if (!isRecord(item) || !text(item.label) || !Array.isArray(item.classes) || !item.classes.length || !item.classes.every(className)) return fail()
      ingredients.push({ classes: [...new Set<string>(item.classes)], label: item.label })
    }
    for (const item of recipe.results) {
      if (!isRecord(item) || !text(item.label) || !className(item.className)) return fail()
      results.push({ className: item.className, label: item.label })
    }
    seen.add(recipe.id)
    recipes.push({ id: recipe.id, title: recipe.title, category: recipe.category as CraftCategory, ingredients, results, notes: recipe.notes, sourcePath: recipe.sourcePath, sourceUrl: recipe.sourceUrl as string })
  }
  return { schema: raw.schema, gameBuild: raw.gameBuild, scriptRevision: raw.scriptRevision as string | number, sourceRevision: raw.sourceRevision, sourceDate: raw.sourceDate, sourceUrl: raw.sourceUrl, registrationUrl: registrationUrl as string | undefined, license: raw.license, licenseUrl: raw.licenseUrl, attribution: raw.attribution, recipes }
}
const normalize = (value: string) => value.toLocaleLowerCase('ru-RU').replaceAll('ё', 'е').trim()
export function searchCraftRecipes(recipes: CraftRecipe[], query: string, category?: CraftCategory, favoritesOnly?: boolean, favorites: string[] = []) {
  const tokens = normalize(query).split(/[\s,;+]+/).filter(Boolean)
  const favoriteSet = new Set(favorites)
  return recipes.filter(recipe => {
    if ((category && recipe.category !== category) || (favoritesOnly && !favoriteSet.has(recipe.id))) return false
    const haystack = normalize([recipe.title, recipe.id, craftCategories[recipe.category], ...recipe.ingredients.flatMap(item => [item.label,...item.classes]), ...recipe.results.flatMap(item=>[item.label,item.className]), ...recipe.notes].join(' '))
    return tokens.every(token=>haystack.includes(token))
  })
}
export function normalizeCraftFavorites(raw: unknown, recipes: CraftRecipe[]): string[] {
  const valid = new Set(recipes.map(recipe=>recipe.id))
  return Array.isArray(raw) ? [...new Set(raw.filter((value): value is string => typeof value === 'string' && valid.has(value)))] : []
}

/** A deep link names precisely one catalogued recipe, never a search query.
 * Repeated or malformed query values are not interpreted as valid IDs.
 */
export function findExactCraftRecipe(recipes: CraftRecipe[], value: unknown): CraftRecipe | null {
  return typeof value === 'string' ? recipes.find(recipe => recipe.id === value) ?? null : null
}


/** Reviewed exact input → static result links for the pinned game catalog.
 * This is not a recipe graph inferred from parent classes or dynamic results.
 * Validate the actual consumer input and unique producer output before linking.
 */
const reviewedIngredientRecipes = [
  ['craftwoodencrate', 'WoodenPlank', 'craftwoodenplank'],
  ['craftimprovisedbag', 'CourierBag', 'craftcourierbag'],
  ['craftarmbandrag', 'Rag', 'craftrag'],
] as const

export function craftIngredientRecipeHref(recipes: CraftRecipe[], consumerId: unknown, ingredientClass: unknown): string | null {
  const match = reviewedIngredientRecipes.find(([id, cls]) => id === consumerId && cls === ingredientClass)
  if (!match) return null
  const [id, cls, producerId] = match
  const consumers = recipes.filter(recipe => recipe.id === id)
  const producers = recipes.filter(recipe => recipe.results.some(result => result.className === cls))
  if (consumers.length !== 1 || !consumers[0].ingredients.some(ingredient => ingredient.classes.includes(cls)) ||
      producers.length !== 1 || producers[0].id !== producerId || producers[0].id === id ||
      recipes.filter(recipe => recipe.id === producerId).length !== 1) return null
  return '/craft?recipe=' + encodeURIComponent(producerId)
}
