// Latin subset of ITU-R M.1677-1. The spaces and slash are this tool's
// text notation, not a claim about the formatting of any DayZ broadcast.
export const morseAlphabet: Readonly<Record<string, string>> = Object.freeze({
  A: '.-', B: '-...', C: '-.-.', D: '-..', E: '.', F: '..-.',
  G: '--.', H: '....', I: '..', J: '.---', K: '-.-', L: '.-..',
  M: '--', N: '-.', O: '---', P: '.--.', Q: '--.-', R: '.-.',
  S: '...', T: '-', U: '..-', V: '...-', W: '.--', X: '-..-', Y: '-.--', Z: '--..',
  0: '-----', 1: '.----', 2: '..---', 3: '...--', 4: '....-', 5: '.....',
  6: '-....', 7: '--...', 8: '---..', 9: '----.',
  '.': '.-.-.-', ',': '--..--', '?': '..--..', '/': '-..-.',
  ':': '---...', '=': '-...-', '-': '-....-', '+': '.-.-.',
  "'": '.----.', '(': '-.--.', ')': '-.--.-', '@': '.--.-.',
})
const reverse = new Map(Object.entries(morseAlphabet).map(([letter, code]) => [code, letter]))
export const morseInputLimit = 2000
export const radioHistoryLimit = 12
export type MorseMode = 'decode' | 'encode'
export type RadioEntry = { mode: MorseMode; input: string; savedAt: number }
export type MorseResult = { text: string; unknown: string[]; tooLong: boolean }

export function convertMorse(raw: string, mode: MorseMode): MorseResult {
  const unknown = new Set<string>()
  if (raw.length > morseInputLimit) return { text: '', unknown: [], tooLong: true }
  let text = ''
  if (mode === 'decode') {
    text = raw.replace(/[·•]/gu, '.').replace(/[−–—]/gu, '-')
      .split('/').map(word => word.trim().split(/\s+/u).filter(Boolean).map(token => {
        const letter = reverse.get(token)
        if (!letter) unknown.add(token.slice(0, 40))
        return letter ?? '�'
      }).join('')).filter(Boolean).join(' ')
  } else {
    text = raw.trim().split(/\s+/u).filter(Boolean).map(word => [...word].map(char => {
      const code = /^[a-z]$/u.test(char) ? morseAlphabet[char.toUpperCase()] : morseAlphabet[char]
      if (!code) unknown.add(char)
      return code ?? '�'
    }).join(' ')).join(' / ')
  }
  return { text, unknown: [...unknown], tooLong: false }
}

// Only accept one explicit pair of labelled metre coordinates. Do not guess
// bare numbers, an access code, grid reference, or broadcast field layout.
export function findRadioCoordinates(text: string, worldSize: number): { x: number; z: number } | null {
  const matches = [...text.matchAll(/(?:^|[\s(;,])([XZ])\s*(?:[:=]\s*|\s+)(\d{1,5}(?:\.\d{1,3})?)(?=$|\s|[);,](?!\d))/giu)]
  if (matches.length !== 2 || matches[0][1].toUpperCase() === matches[1][1].toUpperCase()) return null
  const labels = [...text.matchAll(/(?:^|[\s(;,])[XZ](?=\s|[:=])/giu)]
  if (labels.length !== 2) return null
  const coords = Object.fromEntries(matches.map(([, axis, value]) => [axis.toLowerCase(), Number(value)]))
  return Object.values(coords).every(n => Number.isFinite(n) && n >= 0 && n <= worldSize) ? { x: coords.x, z: coords.z } : null
}

export function parseRadioMeters(raw: string, worldSize: number): number | null {
  const value = raw.trim()
  if (!/^\d{1,5}(?:[.,]\d{1,3})?$/u.test(value)) return null
  const n = Number(value.replace(',', '.'))
  return Number.isFinite(n) && n <= worldSize ? n : null
}

export function parseRadioHistory(raw: string | null): RadioEntry[] {
  try {
    if (!raw || raw.length > 100_000) return []
    const value: unknown = JSON.parse(raw)
    if (!Array.isArray(value)) return []
    return value.slice(0, radioHistoryLimit).flatMap(entry => {
      if (!entry || (entry.mode !== 'decode' && entry.mode !== 'encode') || typeof entry.input !== 'string'
        || typeof entry.savedAt !== 'number' || !Number.isSafeInteger(entry.savedAt) || entry.savedAt < 0
        || entry.savedAt > 8_640_000_000_000_000) return []
      const result = convertMorse(entry.input, entry.mode)
      if (!result.text || result.unknown.length) return []
      return [{ mode: entry.mode, input: entry.input, savedAt: entry.savedAt }]
    })
  } catch {
    return []
  }
}
