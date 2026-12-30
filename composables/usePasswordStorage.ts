import type { PasswordEntry, GeneratorDefaults } from '~/types/generator'
import { parsePasswords, parseDefaults } from '~/utils/personal-data'

const KEYS = {
  passwords: 'dayz-passwords',
  history: 'dayz-passwords-history',
  defaults: 'dayz-generator-defaults'
} as const

export function usePasswordStorage () {
  const passwords = ref<PasswordEntry[]>([])
  const history = ref<PasswordEntry[]>([])
  const defaults = ref<GeneratorDefaults | null>(null)
  const storageError = ref('')
  const blocked = new Set<keyof typeof KEYS>()
  function read<T>(key: keyof typeof KEYS, parse: (raw: unknown)=>T, fallback: T): T {
    try {
      const raw = localStorage.getItem(KEYS[key])
      return raw === null ? fallback : parse(JSON.parse(raw))
    } catch {
      blocked.add(key)
      storageError.value = 'Не удалось прочитать локальные данные. Исходная запись сохранена; изменения этого раздела доступны только до закрытия страницы. Сделайте резервную копию JSON.'
      return fallback
    }
  }
  function load () {
    if (!import.meta.client) return
    passwords.value = read('passwords', parsePasswords, [])
    history.value = read('history', parsePasswords, [])
    defaults.value = read('defaults', parseDefaults, null)
  }
  function write(key: keyof typeof KEYS, value: unknown) {
    if (!import.meta.client || blocked.has(key)) return
    try { localStorage.setItem(KEYS[key], JSON.stringify(value)) }
    catch { storageError.value = 'Не удалось сохранить данные в браузере. Экспортируйте резервную копию JSON перед закрытием страницы.' }
  }
  function savePasswords(value: PasswordEntry[]) { passwords.value = value; write('passwords', value) }
  function saveHistory(value: PasswordEntry[]) { history.value = value; write('history', value) }
  function saveDefaults(value: GeneratorDefaults | null) { defaults.value = value; write('defaults', value) }
  return { passwords, history, defaults, storageError, load, savePasswords, saveHistory, saveDefaults }
}
