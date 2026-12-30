import test from 'node:test'
import assert from 'node:assert/strict'
import {
  MAX_RAID_QUERY, MAX_RAID_ROWS, MAX_RAID_COUNT, MAX_RAID_MULT,
  parseRaidJson, withinRaidRange, readRaidSingle, readRaidMulti, readRaidPlans
} from '../utils/raid-state.ts'

const choices = { walls: new Set(['test-wall']), weapons: new Set(['test-item']) }
const single = { wall: 'test-wall', weapon: 'test-item', mult: 1.25 }
const multi = { wall: 'test-wall', mult: 1.25, ammo: [{ weapon: 'test-item', count: 10 }] }

test('known selections and finite values; malformed or prototype-key input is rejected', () => {
  assert.deepEqual(readRaidSingle(single, choices), single)
  for (const changed of [{ wall: 'constructor' }, { wall: '__proto__' }, { weapon: '' }, { mult: NaN }, { mult: Infinity }, { mult: '10' }, { mult: -1 }, { mult: MAX_RAID_MULT + 1 }]) {
    assert.equal(readRaidSingle({ ...single, ...changed }, choices), null)
  }
  for (const input of [null, [], 42, true]) assert.equal(readRaidSingle(input, choices), null)
})

test('multi input is a detached copy; every row must be valid and bounded', () => {
  const validated = readRaidMulti(multi, choices)
  assert.deepEqual(validated, multi)
  assert.notEqual(validated.ammo[0], multi.ammo[0])
  for (const ammo of [[], [null], ['item'], Array(MAX_RAID_ROWS + 1).fill(multi.ammo[0])]) {
    assert.equal(readRaidMulti({ ...multi, ammo }, choices), null)
  }
  for (const count of [NaN, Infinity, '2', 0, 1.2, MAX_RAID_COUNT + 1]) {
    assert.equal(readRaidMulti({ ...multi, ammo: [{ weapon: 'test-item', count }] }, choices), null)
  }
  assert.equal(withinRaidRange(MAX_RAID_COUNT, MAX_RAID_COUNT, true), true)
})

test('query JSON accepts only a single string within size limit', () => {
  assert.deepEqual(parseRaidJson(JSON.stringify(multi), MAX_RAID_QUERY), multi)
  for (const input of [['{}'], null, 0, '{', ' '.repeat(MAX_RAID_QUERY) + '{}']) {
    assert.equal(parseRaidJson(input, MAX_RAID_QUERY), null)
  }
})

test('saved scenarios skip malformed and repeated entries without affecting valid rows', () => {
  const plan = { ...multi, id: 'scenario-1', name: ' Sample ' }
  assert.deepEqual(readRaidPlans([null, {}, plan, plan, { ...plan, id: 'other', name: '' }], choices),
    [{ ...plan, name: 'Sample' }])
})
