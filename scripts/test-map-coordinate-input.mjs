import { test } from 'node:test'
import assert from 'node:assert/strict'
import { parseCoordinateInput, isSingleCoordinateLine, coordinateInputLimit } from '../utils/map-coordinate-input.ts'
import { routeDraftText, maxRoutePoints } from '../utils/map-routes.ts'

const size = 15360
const expected = { x: 13391.9, z: 6276.5 }
const testSegment = 'X 13391.9 · Z 6276.5'

test('legacy numeric forms and bare comma separator remain unchanged', () => {
  for (const raw of ['13391.9 6276.5','13391.9, 6276.5','13391.9;6276.5','\t13391.9  \t6276.5  ']) {
    assert.deepEqual(parseCoordinateInput(raw,size),expected)
  }
  assert.deepEqual(parseCoordinateInput('13575, 6480',size),{x:13575,z:6480})
  assert.deepEqual(parseCoordinateInput('13391,9',size),{x:13391,z:9})
  assert.deepEqual(parseCoordinateInput('0;15360',size),{x:0,z:size})
  assert.equal(parseCoordinateInput('13391,9 6276,5',size),null)
})

test('one literal X/Z segment or exact emitted waypoint preserves fractions', () => {
  assert.deepEqual(parseCoordinateInput(testSegment,size),expected)
  assert.deepEqual(parseCoordinateInput('1. '+testSegment+' — Начало',size),expected)
  const points=[{x:13391.9,z:6276.5},{x:14391.8,z:6276.5},{x:13391.9,z:6276.5},{x:12390,z:6276.5},{x:12390,z:6276.5},{x:12390.25,z:6276.5},{x:1e-7,z:0},{x:size,z:size}]
  const encoded = routeDraftText('Чернарусь',{name:'QA',points}).split('\n')
  assert.equal(encoded[6].includes('1\u00a0000 м'),true)
  for(const [index,point] of points.entries()) assert.deepEqual(parseCoordinateInput(encoded[5+index],size),point,encoded[5+index])
  const distanceFraction=routeDraftText('Чернарусь',{name:'QA',points:[{x:0,z:0},{x:1234.5,z:0}]}).split('\n')[6]
  assert.match(distanceFraction,/1,23 км/)
  assert.deepEqual(parseCoordinateInput(distanceFraction,size),{x:1234.5,z:0})
  assert.deepEqual(parseCoordinateInput(`${maxRoutePoints}. ${testSegment} — 0 м от предыдущей по прямой · нет направления`,size),expected)
})

test('no full route, prose extraction, swapped/extra labels, bogus suffix, invalid range or nonfinite point', () => {
  for(const raw of [
    '', 'Z 6276.5 · X 13391.9', 'X 13391.9 · Z 6276.5 · Y 2', 'X 13391,9 · Z 6276,5',
    'just '+testSegment, testSegment+' — Начало', '1. '+testSegment, '01. '+testSegment+' — Начало',
    '2. '+testSegment+' — Начало','1. '+testSegment+' — 1 м от предыдущей по прямой · 90° от севера карты',
    '2. '+testSegment+' — prose 1 90°', '2. '+testSegment+' — 1 м от предыдущей по прямой · 360° от севера карты',
    '2. '+testSegment+' — 1 м от предыдущей по прямой · 90° от севера карты 99',
    '2. '+testSegment+' — 1 м от предыдущей по прямой · нет направления',
    `${maxRoutePoints+1}. ${testSegment} — 0 м от предыдущей по прямой · нет направления`,
    'X -1 · Z 2','X 15361 · Z 2','X 1e999 · Z 2','X 1e-9999 · Z 2','X NaN · Z 2','Infinity 1','-1 0','1 2 3',
    testSegment+'\n'+testSegment, testSegment+'\r\n', '1\n2', '1\u20282',
    routeDraftText('Чернарусь',{name:'QA',points:[expected]}),
    ' '.repeat(coordinateInputLimit)+testSegment,
  ]) assert.equal(parseCoordinateInput(raw,size),null,raw)
  assert.equal(parseCoordinateInput(testSegment,12800),null)
  assert.equal(parseCoordinateInput(testSegment,NaN),null)
  assert.equal(parseCoordinateInput('0 0',0),null)
  assert.equal(isSingleCoordinateLine('1\r2'),false)
  assert.equal(isSingleCoordinateLine('1\u20292'),false)
})
