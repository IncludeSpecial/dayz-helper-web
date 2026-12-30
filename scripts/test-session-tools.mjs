import test from 'node:test'
import assert from 'node:assert/strict'
import { initialTimers, startTimer, pauseTimer, remainingTime, finishExpired, parseTimers, durationFromInputs, elapsedTime, pauseWatch, formatTime } from '../utils/session-timers.ts'
import { parseChecklist, mergeChecklists } from '../utils/checklist-storage.ts'
test('countdown pause/resume uses deadline and survives reload', () => {
  const state = initialTimers(), t = state.timers[0]
  startTimer(t, 100000)
  pauseTimer(t, 103500)
  assert.equal(remainingTime(t, 999999), t.duration - 3500)
  startTimer(t, 1000000)
  const restored = parseTimers(JSON.stringify(state))
  assert.ok(restored)
  assert.equal(remainingTime(restored.timers[0], 1001000), t.duration - 4500)
  assert.deepEqual(finishExpired(restored, 9000000), [t.name])
  assert.deepEqual(finishExpired(restored, 9000001), [])
  assert.equal(restored.timers[0].done, true)
})
test('concurrent timers, validation, exact elapsed, and formatting', () => {
  const state = initialTimers()
  state.timers.push({ ...state.timers[0], id:'second', name:'other', duration:1000, remaining:1000 })
  state.timers.forEach(t=>startTimer(t,200))
  assert.deepEqual(finishExpired(state,1200),['other'])
  assert.equal(remainingTime(state.timers[0],1200),1799000)
  assert.equal(parseTimers('{"timers":[]}'),null)
  assert.equal(durationFromInputs(1.5,0),null)
  assert.equal(durationFromInputs(0,0),null)
  assert.equal(durationFromInputs(0,1),1000)
  assert.equal(formatTime(1),'0:01')
  state.stopwatch.started=1000
  pauseWatch(state.stopwatch, 2345)
  assert.equal(elapsedTime(state.stopwatch,9999),1345)
  assert.equal(formatTime(1345,true),'0:01.3')
})
const list = {id:'a',name:'camp',createdAt:'2026-12-30T00:00:00Z',items:[{id:'one',text:'water',checked:false}]}
test('old checklist format parses and repeat import preserves original', () => {
  const incoming = parseChecklist(JSON.stringify([list]))
  const first = mergeChecklists([],incoming,()=> 'new')
  assert.equal(first.added,1)
  assert.equal(mergeChecklists(first.lists,incoming,()=> 'new').skipped,1)
  const changed = {...list,items:[{...list.items[0],checked:true}]}
  const collision = mergeChecklists(first.lists,[changed],()=> 'new')
  assert.equal(collision.lists.length,2)
  assert.equal(collision.lists[0].items[0].checked,false)
  assert.equal(collision.lists[1].id,'new')
  assert.equal(mergeChecklists(collision.lists,[changed],()=> 'another').skipped,1)
})
test('malformed/corrupt checklist completely rejected', () => {
  for (const input of ['{}','null','[null]',JSON.stringify([list,list]),JSON.stringify([{...list,items:[{...list.items[0],checked:'yes'}]}])]) assert.throws(()=>parseChecklist(input))
})
