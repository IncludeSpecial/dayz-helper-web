import type { RaidPlan, RaidSingleState, RaidMultiState } from '~/types/raid'
import { parseRaidJson, readRaidSingle, readRaidMulti, readRaidPlans } from '~/utils/raid-state'

const KEYS = { single: 'raid-single', multi: 'raid-multi', plans: 'raid-plans' } as const
const STORE_LIMIT = 500_000

export function useRaidState(choices: Parameters<typeof readRaidSingle>[1]) {
  const storageError = ref('')
  function read(key: keyof typeof KEYS): unknown {
    if (!import.meta.client) return null
    try { return parseRaidJson(localStorage.getItem(KEYS[key]), STORE_LIMIT) }
    catch {
      storageError.value = 'Локальное хранилище недоступно. Можно продолжить без сохранения.'
      return null
    }
  }
  function write(key: keyof typeof KEYS, value: unknown): boolean {
    if (!import.meta.client) return false
    try {
      if (value === null) localStorage.removeItem(KEYS[key])
      else localStorage.setItem(KEYS[key], JSON.stringify(value))
      storageError.value = ''
      return true
    } catch {
      storageError.value = 'Не удалось сохранить данные в браузере. Попробуйте экспортировать результат.'
      return false
    }
  }
  return {
    storageError,
    loadSingle: () => readRaidSingle(read('single'), choices),
    loadMulti: () => readRaidMulti(read('multi'), choices),
    loadPlans: () => readRaidPlans(read('plans'), choices),
    clearSingle: () => write('single', null),
    clearMulti: () => write('multi', null),
    saveSingle: (state: RaidSingleState) => write('single', state),
    saveMulti: (state: RaidMultiState) => write('multi', state),
    savePlans: (plans: RaidPlan[]) => write('plans', plans)
  }
}
