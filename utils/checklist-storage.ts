import type { Checklist } from '../types/checklist'
export const MAX_LISTS = 100
export const MAX_ITEMS = 300
export const MAX_IMPORT_BYTES = 2 * 1024 * 1024
export const CHECKLIST_TEMPLATES = [
  { name: 'Поход', items: ['Запас еды и воды', 'Одежда по погоде', 'Перевязочные материалы', 'Средства освещения', 'Сверить маршрут и точку встречи'] },
  { name: 'Лагерь', items: ['Проверить запас еды и воды', 'Проверить инструменты и материалы', 'Проверить состояние снаряжения', 'Пополнить медицинские принадлежности', 'Убрать лишние вещи'] },
  { name: 'Холодный регион', items: ['Тёплая сухая одежда', 'Запас еды и воды', 'Средства обогрева', 'Перевязочные материалы', 'Выбрать место отдыха'] },
  { name: 'Засушливый регион', items: ['Запас воды', 'Защита от погоды', 'Запас еды', 'Перевязочные материалы', 'Выбрать маршрут до следующего укрытия'] },
] as const
const validString = (v: unknown, limit: number): v is string => typeof v === 'string' && v.trim().length > 0 && v.length <= limit
const obj = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null && !Array.isArray(v)
export function parseChecklist(raw: string): Checklist[] {
  if (new TextEncoder().encode(raw).byteLength > MAX_IMPORT_BYTES) throw new Error('Файл слишком большой.')
  const parsed: unknown = JSON.parse(raw)
  if (!Array.isArray(parsed) || parsed.length > MAX_LISTS) throw new Error('Неверный формат или слишком много списков.')
  const ids = new Set<string>()
  return parsed.map(list => {
    if (!obj(list) || !validString(list.id, 128) || ids.has(list.id) || !validString(list.name, 160) || typeof list.createdAt !== 'string' || !Number.isFinite(Date.parse(list.createdAt)) || !Array.isArray(list.items) || list.items.length > MAX_ITEMS) throw new Error('Некорректный список.')
    ids.add(list.id)
    const itemIds = new Set<string>()
    const items = list.items.map(item => {
      if (!obj(item) || !validString(item.id, 128) || itemIds.has(item.id) || !validString(item.text, 500) || typeof item.checked !== 'boolean') throw new Error('Некорректный пункт списка.')
      itemIds.add(item.id)
      return { id: item.id, text: item.text, checked: item.checked }
    })
    return { id: list.id, name: list.name, createdAt: list.createdAt, items }
  })
}
export function mergeChecklists(existing: Checklist[], incoming: Checklist[], uid: () => string) {
  const merged = [...existing]
  let added = 0
  let skipped = 0
  // Identity and all content matter; on collisions copy the differing list with a new ID.
  // Ignore IDs of the list itself when checking the copy, so repeated import is idempotent.
  const signature = (list: Checklist) => JSON.stringify([list.name, list.createdAt, list.items.map(i => [i.id, i.text, i.checked])])
  const signatures = new Set(existing.map(signature))
  const ids = new Set(existing.map(x => x.id))
  for (const list of incoming) {
    const sig = signature(list)
    if (signatures.has(sig)) { skipped++; continue }
    let id = list.id
    if (ids.has(id)) { do { id = uid() } while (ids.has(id)) }
    ids.add(id); signatures.add(sig)
    merged.push({ ...list, id }); added++
  }
  if (merged.length > MAX_LISTS) throw new Error('Импорт превышает лимит списков.')
  return { lists: merged, added, skipped }
}
