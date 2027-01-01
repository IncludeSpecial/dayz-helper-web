import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { ingredientCeClasses, ingredientCeRevision, ingredientCeHref, parseIngredientCeLookup, findExactIngredientCeItem } from '../utils/craft-ingredient-links.ts'
import { parseCraftCatalog } from '../utils/craft-catalog.ts'

const raw = JSON.parse(await readFile(new URL('../data/craft-recipes.json', import.meta.url), 'utf8'))
const { recipes } = parseCraftCatalog(raw)
const ingredients = new Set(recipes.flatMap(recipe => recipe.ingredients.flatMap(ingredient => ingredient.classes)))
const regions = ['chernarus', 'livonia', 'sakhal', 'nasdara']
const tables = Object.fromEntries(await Promise.all(regions.map(async region => [region,
  JSON.parse(await readFile(new URL('../public/maps/data/' + region + '-items.json', import.meta.url), 'utf8'))])))

test('each exact ingredient link is present in the pinned catalog and positive CE stock/Usage in every selected region', () => {
  const eligible = [...ingredients].filter(name => regions.every(region => {
    assert.equal(tables[region].revision, ingredientCeRevision)
    const matches = tables[region].items.filter(item => item.id === name)
    return matches.length === 1 && matches[0].nominal > 0 && matches[0].candidateCategories.length > 0
  })).sort()
  assert.deepEqual([...ingredientCeClasses].sort(), eligible)
  assert.equal(eligible.length, 18)
  for (const name of eligible) {
    for (const region of regions) {
      const expected = tables[region].items.find(item => item.id === name)
      assert.equal(findExactIngredientCeItem(tables[region], name), expected)
      assert.equal(ingredientCeHref(name, region), '/map?region=' + region + '&ingredient=' + name)
      assert.deepEqual(parseIngredientCeLookup(new URLSearchParams(ingredientCeHref(name, region).split('?')[1])), { region, className: name })
    }
  }
  assert.notDeepEqual(findExactIngredientCeItem(tables.chernarus, 'SewingKit').candidateCategories, findExactIngredientCeItem(tables.livonia, 'SewingKit').candidateCategories)
  assert.notDeepEqual(findExactIngredientCeItem(tables.chernarus, 'Rope').candidateCategories, findExactIngredientCeItem(tables.sakhal, 'Rope').candidateCategories)
})

test('links and direct lookup reject missing/invalid/ambiguous classes or regions and camera-link mixes', () => {
  for (const cls of ['CourierBag', 'Inventory_Base', 'WaterproofBag_ColorBase', 'Nail', 'WoodenStick', 'LizardPelt', 'Rope ', 'rope', 'Rope_Black', 'constructor', '__proto__', null, ['Rope'], undefined]) {
    assert.equal(ingredientCeHref(cls, 'chernarus'), null)
    assert.equal(findExactIngredientCeItem(tables.chernarus, cls), null)
  }
  for (const region of ['', 'Chernarus', 'chernarus ', 'constructor', null, ['chernarus'], undefined]) assert.equal(ingredientCeHref('Rope', region), null)
  for (const params of [
    'region=chernarus', 'ingredient=Rope', 'ingredient=Rope&region=', 'region=foo&ingredient=Rope',
    'region=chernarus&region=livonia&ingredient=Rope', 'region=chernarus&region=chernarus&ingredient=Rope',
    'region=chernarus&ingredient=Rope&ingredient=Rope', 'region=sakhal&ingredient=Rope&ingredient=SewingKit',
    'region=chernarus&ingredient=Rope%20', 'region=chernarus&ingredient=rope', 'region=chernarus&ingredient=Inventory_Base',
    'region=chernarus&ingredient=Rope&mode=cartographic', 'region=chernarus&ingredient=Rope&x=0',
    'region=chernarus&ingredient=Rope&layers=',
  ]) assert.equal(parseIngredientCeLookup(new URLSearchParams(params)), null, params)
})

test('a stale or incomplete table fails closed; no inferred variant or fallback', () => {
  const row = { id: 'Rope', nominal: 100, min: 70, category: 'tools', usages: ['Industrial'], values: [], tags: [], candidateCategories: ['industrial'] }
  for (const items of [
    [{ ...row, id: 'Rope_Black' }], [{ ...row, id: 'rope' }], [],
    [{ ...row, nominal: 0 }], [{ ...row, nominal: -1 }], [{ ...row, nominal: NaN }],
    [{ ...row, candidateCategories: [] }], [{ ...row, candidateCategories: null }],
    [{ ...row, usages: undefined }], [{ ...row, values: null }], [{ ...row, tags: [1] }],
    [{ ...row, min: undefined }], [{ ...row, category: 42 }], [null],
    [row, { ...row, nominal: 20 }],
  ]) assert.equal(findExactIngredientCeItem({revision: ingredientCeRevision, items}, 'Rope'), null)
  assert.equal(findExactIngredientCeItem({revision: ingredientCeRevision, items: [row, { ...row, id:'Rope_Black' }]}, 'Rope'), row)
  for(const revision of ['older', undefined, null, '', '7d5a029']) {
    assert.equal(findExactIngredientCeItem({ revision, items: [row] }, 'Rope'), null)
  }
})
