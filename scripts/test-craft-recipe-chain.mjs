import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { parseCraftCatalog, craftIngredientRecipeHref, findExactCraftRecipe, searchCraftRecipes, normalizeCraftFavorites } from '../utils/craft-catalog.ts'
import { ingredientCeHref } from '../utils/craft-ingredient-links.ts'

const raw = JSON.parse(await readFile(new URL('../data/craft-recipes.json', import.meta.url), 'utf8'))
const { recipes } = parseCraftCatalog(raw)
const expected = [
  ['craftwoodencrate', 'WoodenPlank', 'craftwoodenplank'],
  ['craftimprovisedbag', 'CourierBag', 'craftcourierbag'],
  ['craftarmbandrag', 'Rag', 'craftrag'],
]

test('exactly three catalogued ingredient links match their unique recipe result and source notes', () => {
  const links = recipes.flatMap(r => r.ingredients.flatMap(i => i.classes.map(c => [
    r.id, c, craftIngredientRecipeHref(recipes, r.id, c)
  ]))).filter(row => row[2] !== null)
  assert.deepEqual(links.sort(), expected.map(([id, cls, result]) => [id, cls, '/craft?recipe=' + result]).sort())
  for (const [id, cls, target] of expected) {
    const source = findExactCraftRecipe(recipes, id), producer = findExactCraftRecipe(recipes, target)
    assert.ok(source.ingredients.some(i => i.classes.includes(cls)))
    assert.ok(producer.results.some(i => i.className === cls))
    assert.ok(producer.sourceUrl.includes(raw.sourceRevision))
  }
  assert.ok(findExactCraftRecipe(recipes, 'craftimprovisedbag').notes.some(n => n.includes('пустой')))
  assert.ok(findExactCraftRecipe(recipes, 'craftrag').notes.some(n => n.includes('Не вся одежда разрешена')))
})

test('these ingredient classes have no CE link, all prior CE links remain distinct', async () => {
  const regions = ['chernarus', 'livonia', 'sakhal', 'nasdara']
  for (const region of regions) {
    const table = JSON.parse(await readFile(new URL('../public/maps/data/' + region + '-items.json', import.meta.url), 'utf8'))
    const ingredientClasses = [...new Set(recipes.flatMap(recipe => recipe.ingredients.flatMap(i => i.classes)))]
    assert.equal(ingredientClasses.filter(cls => ingredientCeHref(cls, region)).length, 18)
    for (const [, cls] of expected) {
      const row = table.items.find(i => i.id === cls)
      assert.equal(row.nominal, 0)
      assert.deepEqual(row.candidateCategories, [])
      assert.equal(ingredientCeHref(cls, region), null)
    }
  }
})

test('ingredient chain fails closed on missing, stale, ambiguous, or non-exact ingredient and producer', () => {
  for (const [id, cls, target] of expected) {
    for (const badClass of [cls.toLowerCase(), cls + ' ', 'Inventory_Base', 'Nail', 'NailBox', 'constructor', null, [cls]]) {
      assert.equal(craftIngredientRecipeHref(recipes, id, badClass), null)
    }
    for (const badId of [target, id.toUpperCase(), id + ' ', 'constructor', undefined, [id]]) {
      assert.equal(craftIngredientRecipeHref(recipes, badId, cls), null)
    }
    const without = recipes.filter(r => r.id !== target || r.id === id)
    assert.equal(craftIngredientRecipeHref(without, id, cls), null)
    const source = findExactCraftRecipe(recipes, id), producer = findExactCraftRecipe(recipes, target)
    assert.equal(craftIngredientRecipeHref(recipes.filter(r => r !== source), id, cls), null)
    assert.equal(craftIngredientRecipeHref(recipes.map(r => r === source ? {...r, ingredients:[] } : r), id, cls), null)
    assert.equal(craftIngredientRecipeHref(recipes.map(r => r === producer ? {...r, results:[] } : r), id, cls), null)
    assert.equal(craftIngredientRecipeHref(recipes.map(r => r === producer ? {...r, results: [{className: cls.toLowerCase(), label:'Incorrect'}]} : r), id, cls), null)
    assert.equal(craftIngredientRecipeHref([...recipes, {...producer, id: 'alternate'}], id, cls), null)
    assert.equal(craftIngredientRecipeHref([...recipes, {...producer, results: []}], id, cls), null)
    assert.equal(craftIngredientRecipeHref([...recipes, source], id, cls), null)
    assert.equal(craftIngredientRecipeHref(recipes.map(r => r === source ? {...r, results: [{className: cls, label:'Self'}]} : r), id, cls), null)
  }
})

test('exact link target independent of filter/favorite and producer can then expose existing CE link', () => {
  const favorites = normalizeCraftFavorites(['craftwoodencrate'], recipes)
  const filtered = searchCraftRecipes(recipes, 'Деревянный ящик', 'tools', true, favorites)
  assert.deepEqual(filtered.map(r => r.id), ['craftwoodencrate'])
  const href = craftIngredientRecipeHref(recipes, filtered[0].id, 'WoodenPlank')
  const target = findExactCraftRecipe(recipes, new URL(href, 'https://example.test').searchParams.get('recipe'))
  assert.equal(target.id, 'craftwoodenplank')
  assert.deepEqual(target.ingredients.flatMap(x => x.classes).filter(cls => ingredientCeHref(cls, 'chernarus')), ['Hacksaw','HandSaw'])
  assert.deepEqual(normalizeCraftFavorites(favorites, recipes), favorites)
  assert.deepEqual(searchCraftRecipes(recipes, 'Деревянный ящик', 'tools', true, favorites), filtered)
})
