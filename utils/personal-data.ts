import type { PasswordEntry, GeneratorDefaults } from '../types/generator'
import type { Note } from '../types/notes'

const MAX_ROWS = 10000
const MAX_FILE = 5 * 1024 * 1024
const record = (value: unknown): value is Record<string, unknown> => !!value && typeof value === 'object' && !Array.isArray(value)
const string = (value: unknown, max: number): value is string => typeof value === 'string' && value.length <= max
const date = (value: unknown): value is string => typeof value === 'string' && Number.isFinite(Date.parse(value))
const fail = (): never => { throw new Error('Неверный формат или слишком большой файл') }
function rows(raw: unknown, kind: string): unknown[] {
  const values = Array.isArray(raw) ? raw : record(raw) && raw.kind === kind && raw.version === 1 ? raw.entries : null
  if (!Array.isArray(values) || values.length > MAX_ROWS) return fail()
  return values
}
export function parsePasswords(raw: unknown): PasswordEntry[] {
  return rows(raw, 'dayz-passwords').map((p) => {
    if (!record(p) || typeof p.password !== 'string' || !/^\d{3,6}$/.test(p.password) ||
        !string(p.source ?? '', 300) || (p.date !== undefined && !date(p.date))) return fail()
    return { password: p.password, source: (p.source ?? '') as string, ...(p.date ? { date: p.date as string } : {}) }
  })
}
export function parseNotes(raw: unknown): Note[] {
  return rows(raw, 'dayz-notes').map((n) => {
    if (!record(n) || !string(n.id, 100) || !n.id || !string(n.title, 300) || !string(n.content, 20000) || !n.content.trim() ||
        !date(n.createdAt) || (n.updatedAt !== undefined && !date(n.updatedAt)) ||
        (n.pinned !== undefined && typeof n.pinned !== 'boolean')) return fail()
    return { id: n.id, title: n.title, content: n.content, createdAt: n.createdAt,
      ...(n.updatedAt ? { updatedAt: n.updatedAt as string } : {}), ...(n.pinned ? { pinned: true } : {}) }
  })
}
export function parseDefaults(raw: unknown): GeneratorDefaults | null {
  if (raw === null) return null
  if (!record(raw) || ![3,4,5,6].includes(raw.length as number) || !Number.isInteger(raw.count) ||
      (raw.count as number)<1 || (raw.count as number)>100 || !string(raw.source ?? '', 300)) return fail()
  return { length: raw.length as number, count: raw.count as number, source: (raw.source ?? '') as string }
}
export function mergePasswords(current: PasswordEntry[], imported: PasswordEntry[]): PasswordEntry[] {
  const seen = new Set(current.map(x => JSON.stringify([x.password,x.source,x.date ?? ''])))
  const out = [...current]
  for (const x of imported) {
    const key = JSON.stringify([x.password,x.source,x.date ?? ''])
    if (!seen.has(key)) { out.push(x); seen.add(key) }
  }
  if (out.length > MAX_ROWS) return fail()
  return out
}
export function mergeNotes(current: Note[], imported: Note[], newId: () => string): Note[] {
  const out = [...current]
  const ids = new Set(out.map(n => n.id))
  const seen = new Set(out.map(n => JSON.stringify([n.title,n.content,n.createdAt,n.updatedAt ?? '',!!n.pinned])))
  for (const n of imported) {
    const key = JSON.stringify([n.title,n.content,n.createdAt,n.updatedAt ?? '',!!n.pinned])
    if (seen.has(key)) continue
    let id = n.id
    if (ids.has(id)) { id = newId(); if (ids.has(id)) return fail() }
    out.push({...n,id}); ids.add(id); seen.add(key)
  }
  if (out.length > MAX_ROWS) return fail()
  return out
}
export async function readBackup(file: File): Promise<unknown> {
  if (file.size > MAX_FILE) return fail()
  return JSON.parse(await file.text())
}
export function backup(kind: 'dayz-notes'|'dayz-passwords', entries: Note[]|PasswordEntry[]): string {
  return JSON.stringify({ kind, version: 1, entries }, null, 2)
}
export function downloadText(content: string, filename: string, type: string) {
  const url = URL.createObjectURL(new Blob([content], {type}))
  const a = document.createElement('a'); a.href = url; a.download = filename; a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
export function csvCell(value: string) {
  // Neutralize spreadsheet formulas. JSON is the lossless backup format.
  return '"' + (/^[\s]*[=+@-]|^[\t\r\n]/.test(value) ? "'" + value : value).replaceAll('"','""') + '"'
}
export function generateCodes(length: number, count: number, random: Crypto = globalThis.crypto): string[] {
  if (![3,4,5,6].includes(length) || !Number.isInteger(count) || count<1 || count>100) return fail()
  const seen = new Set<string>()
  const range = 10 ** length
  const limit = Math.floor(2 ** 32 / range) * range
  const buffer = new Uint32Array(1)
  while (seen.size < count) {
    random.getRandomValues(buffer)
    if (buffer[0]! >= limit) continue
    seen.add(String(buffer[0]! % range).padStart(length,'0'))
  }
  return [...seen]
}
