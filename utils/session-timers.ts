export const MAX_TIMERS = 12
export const MAX_LAPS = 100
export const TIMER_KEY = 'dayz-session-timers-v1'
export const MAX_DURATION = 999 * 60_000
export interface Countdown {
  id: string
  name: string
  duration: number
  remaining: number
  deadline: number | null
  done: boolean
}
export interface Stopwatch {
  accumulated: number
  started: number | null
  laps: number[]
}
export interface TimerState {
  timers: Countdown[]
  stopwatch: Stopwatch
}
export const initialTimers = (): TimerState => ({
  timers: [{ id: 'initial', name: 'Проверка', duration: 30 * 60_000, remaining: 30 * 60_000, deadline: null, done: false }],
  stopwatch: { accumulated: 0, started: null, laps: [] },
})
export function durationFromInputs(minutes: number, seconds: number): number | null {
  if (!Number.isInteger(minutes) || !Number.isInteger(seconds) || minutes < 0 || seconds < 0 || seconds > 59) return null
  const ms = (minutes * 60 + seconds) * 1000
  return ms >= 1000 && ms <= MAX_DURATION ? ms : null
}
export function remainingTime(timer: Countdown, now: number): number {
  return Math.max(0, Math.min(timer.duration, timer.deadline === null ? timer.remaining : timer.deadline - now))
}
export function startTimer(timer: Countdown, now: number) {
  if (timer.deadline !== null) return
  if (timer.done) { timer.remaining = timer.duration; timer.done = false }
  timer.deadline = now + timer.remaining
}
export function pauseTimer(timer: Countdown, now: number) {
  timer.remaining = remainingTime(timer, now)
  timer.deadline = null
  timer.done = timer.remaining === 0
}
export function resetTimer(timer: Countdown) {
  timer.deadline = null
  timer.remaining = timer.duration
  timer.done = false
}
export function finishExpired(state: TimerState, now: number): string[] {
  const names: string[] = []
  for (const t of state.timers) {
    if (t.deadline !== null && t.deadline <= now) {
      pauseTimer(t, now)
      names.push(t.name)
    }
  }
  return names
}
export function elapsedTime(watch: Stopwatch, now: number) {
  return watch.accumulated + (watch.started === null ? 0 : Math.max(0, now - watch.started))
}
export function pauseWatch(watch: Stopwatch, now: number) {
  watch.accumulated = elapsedTime(watch, now)
  watch.started = null
}
export function formatTime(ms: number, tenths = false) {
  const total = tenths ? Math.floor(ms / 1000) : Math.ceil(ms / 1000)
  const h = Math.floor(total / 3600)
  const m = Math.floor(total % 3600 / 60)
  const s = String(total % 60).padStart(2, '0')
  return (h ? h + ':' + String(m).padStart(2, '0') : String(m)) + ':' + s + (tenths ? '.' + Math.floor(ms % 1000 / 100) : '')
}
const integer = (n: unknown, min: number, max: number): n is number => typeof n === 'number' && Number.isSafeInteger(n) && n >= min && n <= max
const timestamp = (n: unknown): n is number | null => n === null || integer(n, 0, 8_640_000_000_000_000)
function record(v: unknown): v is Record<string, unknown> { return typeof v === 'object' && v !== null && !Array.isArray(v) }
export function parseTimers(raw: string): TimerState | null {
  try {
    const data: unknown = JSON.parse(raw)
    if (!record(data) || !Array.isArray(data.timers) || data.timers.length > MAX_TIMERS || !record(data.stopwatch)) return null
    const timers: Countdown[] = []
    const ids = new Set<string>()
    for (const t of data.timers) {
      if (!record(t) || typeof t.id !== 'string' || !t.id || ids.has(t.id) || typeof t.name !== 'string' || !t.name.trim() || t.name.length > 80 || !integer(t.duration, 1000, MAX_DURATION) || !integer(t.remaining, 0, t.duration) || !timestamp(t.deadline) || typeof t.done !== 'boolean') return null
      if (t.done !== (t.remaining === 0) || (t.done && t.deadline !== null)) return null
      ids.add(t.id)
      timers.push({ id: t.id, name: t.name, duration: t.duration, remaining: t.remaining, deadline: t.deadline, done: t.done })
    }
    const w = data.stopwatch
    if (!integer(w.accumulated, 0, Number.MAX_SAFE_INTEGER) || !timestamp(w.started) || !Array.isArray(w.laps) || w.laps.length > MAX_LAPS || !w.laps.every(n => integer(n, 0, Number.MAX_SAFE_INTEGER))) return null
    return { timers, stopwatch: { accumulated: w.accumulated, started: w.started, laps: [...w.laps] } }
  } catch { return null }
}
