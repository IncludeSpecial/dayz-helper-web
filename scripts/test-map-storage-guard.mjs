import { test } from 'node:test'
import assert from 'node:assert/strict'
import { commitMapSnapshot } from '../utils/map-storage-guard.ts'

const key = 'dayz-native-map-v2:chernarus'
const regionKey = 'dayz-native-map-v2:livonia'
const routeKey = 'dayz-map-routes-v1:chernarus'

function mockGlobals(t, initial = {}, locks) {
  const values = new Map(Object.entries(initial))
  const calls = []
  const storage = {
    getItem(k) { calls.push(['get', k]); return values.get(k) ?? null },
    setItem(k, v) { calls.push(['set', k, v]); values.set(k, v) },
  }
  for (const [name, value] of [['localStorage', storage], ['navigator', { locks }]]) {
    const prior = Object.getOwnPropertyDescriptor(globalThis, name)
    Object.defineProperty(globalThis, name, { configurable: true, value })
    t.after(() => prior
      ? Object.defineProperty(globalThis, name, prior)
      : delete globalThis[name])
  }
  return { values, storage, calls }
}

// A FIFO model of cooperating same-origin tabs holding a key-specific lock.
// It guarantees callback sync read/write runs inside that queue.
function mockLocks() {
  const tail = new Map()
  const requested = []
  const locks = {
    request(name, options, callback) {
      requested.push([name, options])
      const previous = tail.get(name) ?? Promise.resolve()
      const current = previous.then(() => callback({ name }))
      tail.set(name, current.catch(() => {}))
      return current
    },
  }
  return { locks, requested }
}

test('absent base is valid; unknown base fails without reading or writing', async t => {
  const { values, calls } = mockGlobals(t)
  assert.deepEqual(await commitMapSnapshot(key, undefined, '{"markers":[]}'), { status: 'failure' })
  assert.deepEqual(calls, [])
  const raw = '{"markers":[{"label":"A"}]}'
  assert.deepEqual(await commitMapSnapshot(key, null, raw), { status: 'saved', raw })
  assert.equal(values.get(key), raw)
  assert.deepEqual(calls, [['get', key], ['set', key, raw]])
})

test('fallback rejects stale exact serialized base including formatting changes', async t => {
  const { values, calls } = mockGlobals(t, { [key]: '{ "markers": [] }' })
  assert.deepEqual(await commitMapSnapshot(key, '{"markers":[]}', '{"markers":[1]}'), { status: 'conflict' })
  assert.equal(values.get(key), '{ "markers": [] }')
  assert.deepEqual(calls, [['get', key]])
})

test('fallback performs compare and write synchronously in one invocation', async t => {
  const { values, calls } = mockGlobals(t, { [key]: 'old' })
  const a = commitMapSnapshot(key, 'old', 'a')
  assert.equal(values.get(key), 'a') // not deferred until awaiting the result
  const b = commitMapSnapshot(key, 'old', 'b')
  assert.deepEqual(await a, { status: 'saved', raw: 'a' })
  assert.deepEqual(await b, { status: 'conflict' })
  assert.deepEqual(calls, [['get', key], ['set', key, 'a'], ['get', key]])
})

test('cooperating simultaneous same-key writes serialize; a stale writer never overwrites', async t => {
  const { locks, requested } = mockLocks()
  const { values, calls } = mockGlobals(t, { [key]: 'old' }, locks)
  const a = commitMapSnapshot(key, 'old', 'a')
  const b = commitMapSnapshot(key, 'old', 'b')
  assert.deepEqual(await Promise.all([a, b]), [{ status: 'saved', raw: 'a' }, { status: 'conflict' }])
  assert.equal(values.get(key), 'a')
  assert.deepEqual(requested, [[key, { mode: 'exclusive' }], [key, { mode: 'exclusive' }]])
  assert.deepEqual(calls, [['get', key], ['set', key, 'a'], ['get', key]])
  assert.deepEqual(await commitMapSnapshot(key, 'a', 'explicit retry'), { status: 'saved', raw: 'explicit retry' })
})

test('missing-key simultaneous cooperating writes do not replace the first creation', async t => {
  const { locks } = mockLocks()
  const { values } = mockGlobals(t, {}, locks)
  const writes = await Promise.all([
    commitMapSnapshot(routeKey, null, 'route A'),
    commitMapSnapshot(routeKey, null, 'route B'),
  ])
  assert.deepEqual(writes, [{ status: 'saved', raw: 'route A' }, { status: 'conflict' }])
  assert.equal(values.get(routeKey), 'route A')
})

test('regional changes cancel a queued write and another key is independently writable', async t => {
  const { locks } = mockLocks()
  const { values, calls } = mockGlobals(t, { [key]: 'A', [regionKey]: 'L', [routeKey]: 'R' }, locks)
  let release
  const hold = locks.request(key, { mode: 'exclusive' }, () => new Promise(resolve => { release = resolve }))
  await Promise.resolve()
  let current = true
  const stale = commitMapSnapshot(key, 'A', 'late', () => current)
  assert.deepEqual(await commitMapSnapshot(regionKey, 'L', 'other region'), { status: 'saved', raw: 'other region' })
  assert.deepEqual(await commitMapSnapshot(routeKey, 'R', 'other kind'), { status: 'saved', raw: 'other kind' })
  current = false
  release()
  await hold
  assert.deepEqual(await stale, { status: 'cancelled' })
  assert.equal(values.get(key), 'A')
  assert.equal(values.get(regionKey), 'other region')
  assert.equal(values.get(routeKey), 'other kind')
  assert.equal(calls.some(([, k]) => k === key), false)
})

test('region guard is checked before lock request and again after reading', async t => {
  const { locks, requested } = mockLocks()
  const { values, calls, storage } = mockGlobals(t, { [key]: 'old' }, locks)
  assert.deepEqual(await commitMapSnapshot(key, 'old', 'new', () => false), { status: 'cancelled' })
  assert.deepEqual(requested, [])
  let current = true
  const read = storage.getItem
  storage.getItem = k => { current = false; return read(k) }
  assert.deepEqual(await commitMapSnapshot(key, 'old', 'new', () => current), { status: 'cancelled' })
  assert.equal(values.get(key), 'old')
  assert.deepEqual(calls, [['get', key]])
})

test('storage read and write exceptions are failures; existing bytes remain exact', async t => {
  const { storage, values } = mockGlobals(t, { [key]: 'previous bytes' })
  const read = storage.getItem
  storage.getItem = () => { throw new DOMException('synthetic blocked storage', 'SecurityError') }
  assert.deepEqual(await commitMapSnapshot(key, 'previous bytes', 'next'), { status: 'failure' })
  storage.getItem = read
  const write = storage.setItem
  storage.setItem = () => { throw new DOMException('synthetic quota', 'QuotaExceededError') }
  assert.deepEqual(await commitMapSnapshot(key, 'previous bytes', 'next'), { status: 'failure' })
  assert.equal(values.get(key), 'previous bytes')
  storage.setItem = write
  assert.deepEqual(await commitMapSnapshot(key, 'previous bytes', 'next'), { status: 'saved', raw: 'next' })
  assert.equal(values.get(key), 'next')
})

test('a supported lock failure never falls through to an unprotected write', async t => {
  const locks = { request() { return Promise.reject(new Error('synthetic lock failure')) } }
  const { values, calls } = mockGlobals(t, { [key]: 'old' }, locks)
  assert.deepEqual(await commitMapSnapshot(key, 'old', 'new'), { status: 'failure' })
  assert.deepEqual(calls, [])
  assert.equal(values.get(key), 'old')
})

test('storage accessor failure and throwing current guard fail safely', async t => {
  mockGlobals(t)
  assert.deepEqual(await commitMapSnapshot(key, null, 'new', () => { throw Error('guard') }), { status: 'failure' })
  Object.defineProperty(globalThis, 'localStorage', { configurable: true, get() { throw new DOMException('blocked', 'SecurityError') } })
  assert.deepEqual(await commitMapSnapshot(key, null, 'new'), { status: 'failure' })
})
