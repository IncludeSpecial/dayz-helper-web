import type { Ammo, RaidMultiState, RaidPlan, RaidSingleState } from '../types/raid'

export const MAX_RAID_ROWS = 16
export const MAX_RAID_COUNT = 100_000
export const MAX_RAID_MULT = 100
export const MAX_RAID_PLANS = 50
export const MAX_PLAN_NAME = 80
export const MAX_RAID_QUERY = 8_000

type RaidChoices = { walls: ReadonlySet<string>; weapons: ReadonlySet<string> }
type RecordValue = Record<string, unknown>
const object = (x: unknown): x is RecordValue => !!x && typeof x === 'object' && !Array.isArray(x)

export function withinRaidRange(value: unknown, max: number, integer = false): value is number {
  return typeof value === 'number' && Number.isFinite(value) && value >= 1 && value <= max &&
    (!integer || Number.isInteger(value))
}

export function parseRaidJson(raw: unknown, limit: number): unknown {
  if (typeof raw !== 'string' || raw.length > limit) return null
  try { return JSON.parse(raw) } catch { return null }
}

function validCommon(value: RecordValue, choices: RaidChoices): value is RecordValue & { wall: string; mult: number } {
  return typeof value.wall === 'string' && choices.walls.has(value.wall) && withinRaidRange(value.mult, MAX_RAID_MULT)
}

export function readRaidSingle(value: unknown, choices: RaidChoices): Required<RaidSingleState> | null {
  if (!object(value) || !validCommon(value, choices) || typeof value.weapon !== 'string' || !choices.weapons.has(value.weapon)) return null
  return { wall: value.wall, mult: value.mult, weapon: value.weapon }
}

function readAmmo(value: unknown, choices: RaidChoices): Ammo[] | null {
  if (!Array.isArray(value) || value.length < 1 || value.length > MAX_RAID_ROWS) return null
  const ammo: Ammo[] = []
  for (const row of value) {
    if (!object(row) || typeof row.weapon !== 'string' || !choices.weapons.has(row.weapon) ||
      !withinRaidRange(row.count, MAX_RAID_COUNT, true)) return null
    ammo.push({ weapon: row.weapon, count: row.count })
  }
  return ammo
}

export function readRaidMulti(value: unknown, choices: RaidChoices): Required<RaidMultiState> | null {
  if (!object(value) || !validCommon(value, choices)) return null
  const ammo = readAmmo(value.ammo, choices)
  return ammo ? { wall: value.wall, mult: value.mult, ammo } : null
}

export function readRaidPlans(value: unknown, choices: RaidChoices): RaidPlan[] {
  if (!Array.isArray(value)) return []
  const plans: RaidPlan[] = []
  const ids = new Set<string>()
  for (const input of value.slice(0, MAX_RAID_PLANS)) {
    if (!object(input) || typeof input.id !== 'string' || !input.id.trim() || input.id.length > 100 ||
      ids.has(input.id) || typeof input.name !== 'string' || !input.name.trim() ||
      input.name.trim().length > MAX_PLAN_NAME) continue
    const plan = readRaidMulti(input, choices)
    if (!plan) continue
    ids.add(input.id)
    plans.push({ ...plan, id: input.id, name: input.name.trim() })
  }
  return plans
}
