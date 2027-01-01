import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { craftRecipeHref, craftRecipeIdForClass } from '../utils/craft-links.ts'
import { parseCraftCatalog, findExactCraftRecipe, searchCraftRecipes, normalizeCraftFavorites } from '../utils/craft-catalog.ts'

const raw = JSON.parse(await readFile(new URL('../data/craft-recipes.json', import.meta.url), 'utf8'))
const { recipes } = parseCraftCatalog(raw)
const supported = [
  ['CourierBag', 'craftcourierbag', ['BurlapSack', 'Rope']],
  ['ImprovisedBag', 'craftimprovisedbag', ['WoodenStick', 'CourierBag']]
]
test('reviewed links resolve exact static result classes in the pinned catalog', () => {
  for (const [cls, id, ingredients] of supported) {
    assert.equal(craftRecipeIdForClass(cls), id)
    assert.equal(craftRecipeHref(cls), '/craft?recipe=' + id)
    const recipe = findExactCraftRecipe(recipes, id)
    assert.equal(recipe.category, 'equipment')
    assert.deepEqual(recipe.results.map(result => result.className), [cls])
    assert.deepEqual(recipe.ingredients.flatMap(ingredient => ingredient.classes), ingredients)
    assert.ok(recipe.sourceUrl.includes(raw.sourceRevision))
  }
})
test('all four regional CE tables contain the exact two classes; no other CE class gets a link', async () => {
  for (const region of ['chernarus', 'livonia', 'sakhal', 'nasdara']) {
    const data = JSON.parse(await readFile(new URL('../public/maps/data/' + region + '-items.json', import.meta.url), 'utf8'))
    const linked = data.items.filter(item => craftRecipeHref(item.id) !== null)
    assert.deepEqual(linked.map(item => item.id).sort(), supported.map(([cls]) => cls).sort())
    for (const item of linked) assert.equal(item.nominal, 0)
    // An ingredient may have a positive nominal or differing usage by region,
    // but no recipe-result link is inferred from this.
    assert.equal(craftRecipeHref(data.items.find(item => item.id === 'Rope').id), null)
  }
})
test('exact match only: no similar class, parent class, or prototype-key match', () => {
  for (const cls of ['FurCourierBag', 'FurImprovisedBag', 'courierbag', 'CourierBag ', 'Inventory_Base', 'constructor', '__proto__', null, ['CourierBag'], undefined]) {
    assert.equal(craftRecipeIdForClass(cls), null)
    assert.equal(craftRecipeHref(cls), null)
  }
})
test('deep-link resolution is exact and independent of existing query and favorites filters', () => {
  const favs = normalizeCraftFavorites(['craftimprovisedbag'], recipes)
  const filtered = searchCraftRecipes(recipes, 'мешковины', 'equipment', true, favs)
  assert.ok(!filtered.some(recipe => recipe.id === 'craftcourierbag'))
  assert.equal(findExactCraftRecipe(recipes, 'craftcourierbag').id, 'craftcourierbag')
  assert.deepEqual(normalizeCraftFavorites(favs, recipes), favs)
  assert.deepEqual(searchCraftRecipes(recipes, 'мешковины', 'equipment', true, favs), filtered)
  for(const id of ['craftcourier','CraftCourierBag',' craftcourierbag','constructor', ['craftcourierbag','craftimprovisedbag'], null, undefined]) {
    assert.equal(findExactCraftRecipe(recipes,id), null)
  }
})
