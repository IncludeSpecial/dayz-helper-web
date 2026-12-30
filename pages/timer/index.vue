<template>
  <PageContainer>
    <PageHeader title="Таймер" description="Параллельные отсчёты и секундомер. Состояние сохраняется при переходах и перезагрузке." back-to="/" back-label="На главную" />
    <div class="grid gap-4 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
      <section class="rounded-xl border border-border bg-card p-4 sm:p-6 space-y-4" aria-labelledby="countdown-title">
        <h2 id="countdown-title" class="text-xl font-semibold">Обратные отсчёты</h2>
        <p class="text-sm text-muted-foreground">Задайте собственные интервалы по правилам вашего сервера. Быстрые длительности не являются нормативами DayZ 1.30.</p>
        <form class="space-y-3 rounded-lg border border-border p-3" @submit.prevent="addTimer">
          <Label for="timer-name">Название</Label>
          <Input id="timer-name" v-model="name" maxlength="80" placeholder="Например, проверка лагеря" />
          <div class="flex flex-wrap gap-2" aria-label="Быстрые длительности" role="group">
            <Button v-for="m in [1,5,15,30,60]" :key="m" type="button" :variant="minutes === m && seconds === 0 ? 'default' : 'outline'" class="min-h-11" @click="minutes = m; seconds = 0">{{ m }} мин</Button>
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div><Label for="countdown-minutes">Минут</Label><Input id="countdown-minutes" v-model.number="minutes" type="number" inputmode="numeric" min="0" max="999" step="1" /></div>
            <div><Label for="countdown-seconds">Секунд</Label><Input id="countdown-seconds" v-model.number="seconds" type="number" inputmode="numeric" min="0" max="59" step="1" /></div>
          </div>
          <Button type="submit" class="min-h-11 w-full" :disabled="!duration || state.timers.length >= MAX_TIMERS">Добавить таймер</Button>
          <p v-if="state.timers.length >= MAX_TIMERS" class="text-xs text-muted-foreground">Не более {{ MAX_TIMERS }} таймеров.</p>
        </form>
        <article v-for="timer in state.timers" :key="timer.id" class="space-y-3 rounded-lg border border-border p-3">
          <div class="flex items-start justify-between gap-2">
            <div class="min-w-0">
              <h3 class="font-medium break-words">{{ timer.name }}</h3>
              <p class="text-sm text-muted-foreground">{{ timer.done ? 'Время вышло' : timer.deadline !== null ? 'Идёт отсчёт' : timer.remaining < timer.duration ? 'На паузе' : 'Готов к запуску' }}</p>
            </div>
            <Button type="button" variant="ghost" class="min-h-11 min-w-11" :aria-label="'Удалить таймер: ' + timer.name" @click="removeTimer(timer.id)">×</Button>
          </div>
          <div class="font-mono text-4xl tabular-nums" :class="timer.done ? 'text-primary font-bold' : ''" role="timer" :aria-label="'Осталось ' + formatTime(remainingTime(timer, now))">{{ formatTime(remainingTime(timer, now)) }}</div>
          <progress :value="timer.duration - remainingTime(timer, now)" :max="timer.duration" :aria-label="'Прогресс ' + timer.name" class="w-full h-2 accent-primary" />
          <div class="flex flex-wrap gap-2">
            <Button v-if="timer.deadline === null" class="min-h-11" @click="start(timer)">{{ timer.done ? 'Повторить' : timer.remaining < timer.duration ? 'Продолжить' : 'Старт' }}</Button>
            <Button v-else variant="outline" class="min-h-11" @click="pause(timer)">Пауза</Button>
            <Button variant="outline" class="min-h-11" @click="reset(timer)">Сброс</Button>
          </div>
        </article>
        <p v-if="!state.timers.length" class="text-sm text-muted-foreground">Добавьте первый таймер.</p>
      </section>
      <section class="rounded-xl border border-border bg-card p-4 sm:p-6 space-y-4 self-start" aria-labelledby="stopwatch-title">
        <h2 id="stopwatch-title" class="text-xl font-semibold">Секундомер</h2>
        <div class="font-mono text-4xl tabular-nums break-all" role="timer">{{ formatTime(elapsedTime(state.stopwatch, now), true) }}</div>
        <div class="flex flex-wrap gap-2">
          <Button v-if="state.stopwatch.started === null" class="min-h-11" @click="startWatch">{{ state.stopwatch.accumulated ? 'Продолжить' : 'Старт' }}</Button>
          <template v-else>
            <Button variant="outline" class="min-h-11" @click="stopWatch">Пауза</Button>
            <Button variant="secondary" class="min-h-11" :disabled="state.stopwatch.laps.length >= MAX_LAPS" @click="lap">Круг</Button>
          </template>
          <Button variant="outline" class="min-h-11" @click="clearWatch">Сброс</Button>
        </div>
        <div v-if="state.stopwatch.laps.length" class="max-h-64 overflow-auto">
          <table class="w-full text-sm text-left">
            <caption class="text-left font-medium mb-2">Круги</caption>
            <thead><tr><th>№</th><th>Круг</th><th>Всего</th></tr></thead>
            <tbody><tr v-for="(value,i) in state.stopwatch.laps" :key="i" class="border-t border-border"><td class="py-2">{{ i+1 }}</td><td class="font-mono">{{ formatTime(value - (state.stopwatch.laps[i-1] ?? 0), true) }}</td><td class="font-mono">{{ formatTime(value, true) }}</td></tr></tbody>
          </table>
        </div>
      </section>
    </div>
    <section class="mt-4 rounded-lg border border-border p-4 space-y-2" aria-label="Уведомления">
      <p class="text-sm font-semibold">Уведомления</p>
      <p class="text-sm text-muted-foreground">Отсчёт учитывает прошедшее время даже в фоновой вкладке. Если страница закрыта или браузер приостановил её, сигнал появится только после возвращения; системные уведомления не гарантированы.</p>
      <Button v-if="notificationPermission === 'default'" variant="outline" class="min-h-11" @click="requestPermission">Разрешить уведомления</Button>
      <p v-else class="text-sm text-muted-foreground">{{ notificationPermission === 'granted' ? 'Уведомления разрешены.' : 'Системные уведомления недоступны или запрещены.' }}</p>
      <p v-if="status" role="status" class="text-primary break-words">{{ status }}</p>
      <p v-if="storageError" role="alert" class="text-sm text-destructive">{{ storageError }}</p>
    </section>
  </PageContainer>
</template>
<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { Button } from '~/components/ui/button'
import { Label } from '~/components/ui/label'
import { Input } from '~/components/ui/input'
import { type Countdown, initialTimers, TIMER_KEY, MAX_TIMERS, MAX_LAPS, durationFromInputs, remainingTime, startTimer, pauseTimer, resetTimer, finishExpired, elapsedTime, pauseWatch, formatTime, parseTimers } from '~/utils/session-timers'
definePageMeta({ layout: 'default' })
useSeoMeta({ title: 'Таймер', description: 'Параллельные таймеры и секундомер для DayZ.' })
const state = ref(initialTimers())
const now = ref(0)
const name = ref('')
const minutes = ref(30)
const seconds = ref(0)
const duration = computed(() => durationFromInputs(minutes.value, seconds.value))
const status = ref('')
const storageError = ref('')
const notificationPermission = ref<NotificationPermission>('denied')
let tickHandle: ReturnType<typeof setInterval> | undefined
let audio: AudioContext | undefined
function save () {
  try { localStorage.setItem(TIMER_KEY, JSON.stringify(state.value)); storageError.value = '' }
  catch { storageError.value = 'Не удалось сохранить таймеры в браузере.' }
}
function tick (signal = true) {
  now.value = Date.now()
  const expired = finishExpired(state.value, now.value)
  if (!expired.length) return
  save()
  status.value = 'Время вышло: ' + expired.join(', ')
  if (signal && notificationPermission.value === 'granted') {
    try { new Notification('DayZ Helper — Таймер', { body: status.value }) } catch { /* browser may suspend notification delivery */ }
  }
  if (signal && audio?.state === 'running') {
    const osc = audio.createOscillator()
    const gain = audio.createGain()
    osc.connect(gain); gain.connect(audio.destination)
    osc.frequency.value = 880
    gain.gain.setValueAtTime(0.1, audio.currentTime)
    gain.gain.exponentialRampToValueAtTime(0.001, audio.currentTime + 0.3)
    osc.start(); osc.stop(audio.currentTime + 0.3)
  }
}
function addTimer () {
  if (!duration.value || state.value.timers.length >= MAX_TIMERS) return
  const ms = duration.value
  state.value.timers.push({ id: crypto.randomUUID?.() ?? String(Date.now() + Math.random()), name: name.value.trim() || 'Таймер ' + (state.value.timers.length + 1), duration: ms, remaining: ms, deadline: null, done: false })
  name.value = ''; save()
}
function start (t: Countdown) {
  try { if (typeof AudioContext !== 'undefined') { audio ??= new AudioContext(); void audio.resume().catch(() => {}) } } catch { /* optional sound */ }
  tick(); startTimer(t, now.value); save()
}
function pause (t: Countdown) { tick(); pauseTimer(t, now.value); save() }
function reset (t: Countdown) { resetTimer(t); save() }
function removeTimer (id: string) { state.value.timers = state.value.timers.filter(t => t.id !== id); save() }
function startWatch () { tick(); if (state.value.stopwatch.started === null) state.value.stopwatch.started = now.value; save() }
function stopWatch () { tick(); pauseWatch(state.value.stopwatch, now.value); save() }
function clearWatch () { state.value.stopwatch = { accumulated: 0, started: null, laps: [] }; save() }
function lap () { tick(); if (state.value.stopwatch.started !== null && state.value.stopwatch.laps.length < MAX_LAPS) { state.value.stopwatch.laps.push(elapsedTime(state.value.stopwatch, now.value)); save() } }
async function requestPermission () {
  try { notificationPermission.value = await Notification.requestPermission() } catch { notificationPermission.value = 'denied' }
}
function handleVisibility () { if (!document.hidden) tick() }
function handleStorage (event: StorageEvent) {
  if (event.key !== TIMER_KEY || !event.newValue) return
  const parsed = parseTimers(event.newValue)
  if (parsed) { state.value = parsed; tick(false) }
}
onMounted(() => {
  try {
    const raw = localStorage.getItem(TIMER_KEY)
    if (raw) { const parsed = parseTimers(raw); if (parsed) state.value = parsed; else storageError.value = 'Не удалось прочитать сохранённые таймеры.' }
  } catch { storageError.value = 'Хранилище браузера недоступно.' }
  if (typeof Notification !== 'undefined') notificationPermission.value = Notification.permission
  tick(false)
  tickHandle = setInterval(tick, 100)
  document.addEventListener('visibilitychange', handleVisibility)
  window.addEventListener('storage', handleStorage)
})
onBeforeUnmount(() => {
  clearInterval(tickHandle)
  document.removeEventListener('visibilitychange', handleVisibility)
  window.removeEventListener('storage', handleStorage)
  void audio?.close().catch(() => {})
})
</script>
