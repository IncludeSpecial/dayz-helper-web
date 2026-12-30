import { test } from 'node:test'
import assert from 'node:assert/strict'
import { Buffer } from 'node:buffer'
import { readFile } from 'node:fs/promises'
import ts from 'typescript'

const source = await readFile(new URL('../utils/morse.ts', import.meta.url), 'utf8')
const compiled = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 } }).outputText
const { convertMorse, findRadioCoordinates, parseRadioMeters, parseRadioHistory, morseAlphabet, morseInputLimit, radioHistoryLimit } = await import('data:text/javascript;base64,' + Buffer.from(compiled).toString('base64'))

test('known Morse and every supported character round-trip, including literal slash', () => {
  assert.equal(convertMorse('... --- ... / - . ... -', 'decode').text, 'SOS TEST')
  assert.equal(convertMorse('··· −−− ···', 'decode').text, 'SOS')
  assert.equal(convertMorse('sos test', 'encode').text, '... --- ... / - . ... -')
  const chars = Object.keys(morseAlphabet).join('')
  assert.deepEqual(convertMorse(convertMorse(chars, 'encode').text, 'decode'), { text: chars, unknown: [], tooLong: false })
  assert.equal(new Set(Object.values(morseAlphabet)).size, chars.length)
})
test('unrecognized characters are explicit; oversize inputs are rejected', () => {
  assert.deepEqual(convertMorse('... ...---... / a', 'decode'), { text: 'S� �', unknown: ['...---...', 'a'], tooLong: false })
  assert.deepEqual(convertMorse('ßя', 'encode').unknown, ['ß', 'я'])
  assert.deepEqual(convertMorse(' / / ', 'decode'), { text: '', unknown: [], tooLong: false })
  assert.equal(convertMorse('.'.repeat(morseInputLimit + 1), 'decode').tooLong, true)
})
test('only exactly one labelled coordinate pair may be suggested', () => {
  assert.deepEqual(findRadioCoordinates('X: 1234.125 Z=5678', 16384), { x: 1234.125, z: 5678 })
  assert.deepEqual(findRadioCoordinates('Z 0 X 16384', 16384), { x: 16384, z: 0 })
  for (const value of ['1234 5678', 'ACCESS 1234', 'X: 1 Z: -2', 'X: 1 Z: 2 X: 3', 'X: 1 Z: 2.12345', 'X: 1 Z: 2,55', 'X: 16385 Z: 2', 'X: 1 Z: 2.']) assert.equal(findRadioCoordinates(value, 16384), null, value)
})
test('explicit metre fields reject ambiguous formats and enforce world bounds', () => {
  assert.equal(parseRadioMeters('12,5', 16384), 12.5)
  assert.equal(parseRadioMeters('16384', 16384), 16384)
  assert.equal(parseRadioMeters('0', 16384), 0)
  for (const value of ['', '-1', '+1', '0x1', '2e3', '1 234', '16384.1', '1.2345', '12.']) assert.equal(parseRadioMeters(value, 16384), null, value)
})
test('history validation caps entries, rejects corrupt schema and never retains bad inputs', () => {
  const valid = { mode: 'encode', input: 'SOS', savedAt: 12 }
  assert.deepEqual(parseRadioHistory('[]'), [])
  assert.deepEqual(parseRadioHistory('broken'), [])
  assert.deepEqual(parseRadioHistory(JSON.stringify([valid, null, { ...valid, input: 'СОС' }, { ...valid, mode: 'invalid' }, { ...valid, savedAt: -1 }])), [valid])
  assert.equal(parseRadioHistory(JSON.stringify(Array(50).fill(valid))).length, radioHistoryLimit)
})
