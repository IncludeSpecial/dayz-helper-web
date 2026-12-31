import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { Buffer } from 'node:buffer'
import ts from 'typescript'

const url = source => 'data:text/javascript;base64,' + Buffer.from(source).toString('base64')
const compile = async path => ts.transpileModule(await readFile(new URL('../utils/' + path, import.meta.url), 'utf8'), { compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 } }).outputText
const version = url(await compile('dayz-version.ts'))
const { parseSharedView, buildSharedViewUrl, parsePublicMapLayers, normalizePublicMapLayers, isPublicMapLayer, chernarusCartographicLayers, chernarusNeutralCartographicLayers, isMapModeForTerrain, isPublicMapLayerForTerrain } =
  await import(url((await compile('map-workspace.ts')).replace("'./dayz-version'", JSON.stringify(version))))
const base = 'https://team.ne-nas.ru/map'
const view = { region: 'chernarus', mode: 'schematic', x: 1234.5, z: 5789, zoom: -2.5 }
const params = values => new URLSearchParams({ region: view.region, mode: view.mode, x: String(view.x), z: String(view.z), zoom: String(view.zoom), ...values })

test('legacy links remain identical and do not request layer overrides', () => {
  assert.deepEqual(parseSharedView(params({})), view)
  assert.equal(new URL(buildSharedViewUrl(base, view)).searchParams.has('layers'), false)
  assert.equal(parseSharedView(params({ x: '16000' })), null)
  assert.equal(parseSharedView(params({ mode: 'relief' })), null)
  assert.equal(parseSharedView(params({ zoom: '20' })), null)
})
test('selected layers roundtrip canonical ordering and explicit empty selection', () => {
  assert.ok(chernarusCartographicLayers.includes('natural:sea'))
  assert.ok(chernarusCartographicLayers.includes('labels:spawn'))
  const withLayers = { ...view, layers: chernarusCartographicLayers }
  const link = new URL(buildSharedViewUrl(base, withLayers))
  assert.deepEqual(parseSharedView(link.searchParams), { ...view, layers: normalizePublicMapLayers(chernarusCartographicLayers) })
  assert.deepEqual(parseSharedView(new URL(buildSharedViewUrl(base, { ...view, layers: [] })).searchParams), { ...view, layers: [] })
  assert.equal(parsePublicMapLayers(new URLSearchParams('layers='))?.length, 0)
})
test('invalid layer fields never apply even partially; preserved valid legacy view', () => {
  for (const raw of ['ce:path,secret-123', 'ce:path,ce:path', 'ce:path,', 'CE:path', ' ce:path', 'ce:path,poi:__proto__', 'a'.repeat(1025), 'poi:water%00']) {
    assert.equal(parsePublicMapLayers(params({ layers: raw })), undefined, raw)
    assert.deepEqual(parseSharedView(params({ layers: raw })), view)
  }
  assert.equal(parsePublicMapLayers(new URLSearchParams('layers=ce:path&layers=ce:rail')), undefined)
})
test('builder strips arbitrary state in both base URL and supplied view', () => {
  const dirty = { ...view, layers: ['ce:path', 'ce:path', 'poi:water', ' private-marker', { id: 'secret' }, 'route:home'], markers:[{ label:'Camp secret', x:1,z:2 }], route:'privateroute', item:'private item', search:'private query', preferences: { x:'private' } }
  const result = new URL(buildSharedViewUrl(base + '?secret=abc&markers=camp#secret', dirty))
  assert.equal(result.hash,'')
  assert.deepEqual([...result.searchParams.keys()], ['region','mode','x','z','zoom','layers'])
  assert.deepEqual(parseSharedView(result.searchParams).layers,['ce:path','poi:water'])
  assert.ok(!result.href.includes('private') && !result.href.includes('secret'))
})
test('whitelist covers all published public CE category IDs, no arbitrary names', async () => {
  for (const region of ['chernarus','livonia','sakhal','nasdara']) {
    const data=JSON.parse(await readFile(new URL('../public/maps/data/'+region+'.json',import.meta.url)))
    for (const category of data.categories) assert.ok(isPublicMapLayer('poi:'+category.id),category.id)
  }
  assert.equal(isPublicMapLayer('poi:secret'),false)
  assert.equal(isPublicMapLayer('__proto__'),false)
  assert.equal(isPublicMapLayer(null),false)
})
test('neutral cartographic mode roundtrips only on Chernarus; old mode links unchanged',()=>{
 const neutral={...view,mode:'cartographic',layers:chernarusNeutralCartographicLayers}
 assert.ok(isMapModeForTerrain('cartographic','chernarus'))
 assert.equal(isMapModeForTerrain('cartographic','livonia'),false)
 assert.equal(isMapModeForTerrain('bad-mode','chernarus'),false)
 assert.deepEqual(parseSharedView(new URL(buildSharedViewUrl(base,neutral)).searchParams),{...neutral,layers:normalizePublicMapLayers(neutral.layers,'chernarus')})
 for(const region of ['livonia','sakhal','nasdara']) {
  assert.equal(parseSharedView(params({mode:'cartographic',region})),null)
  assert.throws(()=>buildSharedViewUrl(base,{...neutral,region}))
 }
 assert.ok(isMapModeForTerrain('relief','livonia'))
 assert.equal(isMapModeForTerrain('relief','chernarus'),false)
 assert.equal(chernarusCartographicLayers.includes('origins:ce'),false)
 assert.ok(chernarusNeutralCartographicLayers.includes('origins:ce'))
 assert.ok(chernarusNeutralCartographicLayers.includes('ce:vegetation'))
 assert.ok(chernarusNeutralCartographicLayers.includes('exact-vegetation'))
 assert.equal(chernarusCartographicLayers.includes('exact-vegetation'),false)
 assert.equal(chernarusNeutralCartographicLayers.includes('loot-extents'),false)
})
test('new CE origins/loot extents share only in supported Chernarus, no hidden state',()=>{
 const withExtents={...view,mode:'cartographic',layers:['origins:ce','loot-extents'],lootFilter:'private',query:'sensitive'}
 const link=new URL(buildSharedViewUrl(base,withExtents))
 assert.deepEqual(parseSharedView(link.searchParams),{...view,mode:'cartographic',layers:['loot-extents','origins:ce']})
 assert.ok(!link.href.includes('private')&&!link.href.includes('sensitive'))
 for(const region of ['livonia','sakhal','nasdara']) {
  assert.equal(isPublicMapLayerForTerrain('loot-extents',region),false)
  assert.deepEqual(parseSharedView(params({region,layers:'ce:path,loot-extents'})),{...view,region})
  assert.deepEqual(parseSharedView(new URL(buildSharedViewUrl(base,{...view,region,layers:['ce:path','origins:ce']})).searchParams),{...view,region,layers:['ce:path']})
 }
})
test('raster road pilot shares only for Chernarus, never part of ordinary presets',()=>{
 const pilot={...view,mode:'cartographic',layers:['ce:rail','roads:raster-pilot']}
 assert.deepEqual(parseSharedView(new URL(buildSharedViewUrl(base,pilot)).searchParams),pilot)
 assert.equal(chernarusNeutralCartographicLayers.includes('roads:raster-pilot'),false)
 assert.equal(isPublicMapLayerForTerrain('roads:raster-pilot','livonia'),false)
 assert.deepEqual(parseSharedView(new URL(buildSharedViewUrl(base,{...view,region:'livonia',layers:['roads:raster-pilot','ce:rail']})).searchParams),{...view,region:'livonia',layers:['ce:rail']})
})
test('Christmas 2026 presentation shares only with the checked regions and defaults off',()=>{
 const flag='seasonal:christmas-2026'
 assert.equal(chernarusNeutralCartographicLayers.includes(flag),false)
 for (const region of ['sakhal','nasdara']) {
  const seasonal={...view,region,layers:[flag]}
  assert.ok(isPublicMapLayerForTerrain(flag,region))
  assert.deepEqual(parseSharedView(new URL(buildSharedViewUrl(base,seasonal)).searchParams),seasonal)
 }
 for (const region of ['chernarus','livonia']) {
  assert.equal(isPublicMapLayerForTerrain(flag,region),false)
  assert.deepEqual(parseSharedView(params({region,layers:`${flag},poi:water`})),{...view,region})
  assert.deepEqual(parseSharedView(new URL(buildSharedViewUrl(base,{...view,region,layers:[flag,'poi:water']})).searchParams),{...view,region,layers:['poi:water']})
 }
})

test('Chernarus Usage shares one exact independent class only; zero flags and other regions are excluded', async () => {
 const manifest=JSON.parse(await readFile(new URL('../public/maps/data/usage-v1/manifest.json',import.meta.url)))
 for(const {id} of manifest.classes){
  const flag='usage:'+id
  assert.ok(isPublicMapLayer(flag))
  assert.ok(isPublicMapLayerForTerrain(flag,'chernarus'))
  assert.ok(!isPublicMapLayerForTerrain(flag,'livonia'))
  assert.ok(!chernarusCartographicLayers.includes(flag) && !chernarusNeutralCartographicLayers.includes(flag))
  const shared={...view,layers:[flag]}
  assert.deepEqual(parseSharedView(new URL(buildSharedViewUrl(base,shared)).searchParams),shared)
 }
 for(const id of manifest.zeroUsageFlags)assert.equal(isPublicMapLayer('usage:'+id),false)
 assert.equal(parsePublicMapLayers(params({layers:'usage:Military,usage:Coast'})),undefined)
 assert.equal(parsePublicMapLayers(params({layers:'usage:Town'})),undefined)
 assert.equal(parsePublicMapLayers(params({layers:'usage:military'})),undefined)
 assert.deepEqual(normalizePublicMapLayers(['usage:Coast','usage:Military','ce:rail'],'chernarus'),['ce:rail','usage:Military'])
 assert.deepEqual(normalizePublicMapLayers(['usage:Coast','ce:rail'],'sakhal'),['ce:rail'])
})

test('Christmas standard examples have separate region-restricted share flag and never affect defaults',()=>{
 const flag='seasonal:christmas-2026-baseline',explicit='seasonal:christmas-2026'
 assert.equal(chernarusCartographicLayers.includes(flag),false)
 assert.equal(chernarusNeutralCartographicLayers.includes(flag),false)
 for(const region of ['chernarus','livonia']){
  const example={...view,region,layers:[flag]}
  assert.ok(isPublicMapLayerForTerrain(flag,region))
  assert.equal(isPublicMapLayerForTerrain(explicit,region),false)
  assert.deepEqual(parseSharedView(new URL(buildSharedViewUrl(base,example)).searchParams),example)
  assert.deepEqual(parseSharedView(params({region,layers:flag+','+explicit})),{...view,region})
 }
 for(const region of ['sakhal','nasdara']){
  assert.equal(isPublicMapLayerForTerrain(flag,region),false)
  assert.deepEqual(parseSharedView(params({region,layers:flag+',poi:water'})),{...view,region})
  assert.deepEqual(parseSharedView(new URL(buildSharedViewUrl(base,{...view,region,layers:[flag,explicit]})).searchParams),{...view,region,layers:[explicit]})
 }
})
