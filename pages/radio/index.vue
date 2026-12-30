<template>
  <PageContainer>
    <PageHeader
      title="Декодер Морзе"
      description="Запишите короткие и длинные сигналы из игровой рации. Инструмент переводит текст локально, без микрофона."
      back-to="/"
      back-label="На главную"
    />

    <section class="grid min-w-0 gap-4 lg:grid-cols-2" aria-label="Перевод азбуки Морзе">
      <div class="min-w-0 space-y-4 rounded-xl border border-border bg-card p-4 sm:p-5">
        <div class="flex flex-wrap gap-2" role="group" aria-label="Режим перевода">
          <Button type="button" class="min-h-11" :variant="mode === 'decode' ? 'default' : 'outline'" :aria-pressed="mode === 'decode'" @click="setMode('decode')">Морзе → текст</Button>
          <Button type="button" class="min-h-11" :variant="mode === 'encode' ? 'default' : 'outline'" :aria-pressed="mode === 'encode'" @click="setMode('encode')">Текст → Морзе</Button>
        </div>

        <div class="space-y-2">
          <label class="block text-sm font-medium" for="radio-input">{{ mode === 'decode' ? 'Входящие сигналы' : 'Исходный текст' }}</label>
          <textarea
            id="radio-input"
            v-model="drafts[mode]"
            class="block min-h-32 w-full resize-y rounded-md border border-input bg-background p-3 font-mono text-base focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
            :placeholder="mode === 'decode' ? '... --- ... / - . ... -' : 'SOS TEST'"
            :maxlength="morseInputLimit"
            aria-describedby="radio-input-hint"
            autocapitalize="off"
            autocomplete="off"
            :spellcheck="false"
          />
          <p id="radio-input-hint" class="text-sm text-muted-foreground">
            {{ mode === 'decode' ? 'Пробел — между буквами. Косая черта / — между словами. Кнопки добавляют знаки в конец строки.' : 'Латинские буквы A–Z, цифры и базовые знаки препинания. Пробелы разделяют слова.' }}
          </p>
        </div>

        <div v-if="mode === 'decode'" class="flex flex-wrap gap-2" role="group" aria-label="Клавиши Морзе">
          <Button type="button" variant="outline" class="min-h-11 min-w-11 font-mono text-lg" aria-label="Точка" @click="addSignal('.')">·</Button>
          <Button type="button" variant="outline" class="min-h-11 min-w-11 font-mono text-lg" aria-label="Тире" @click="addSignal('-')">−</Button>
          <Button type="button" variant="outline" class="min-h-11" @click="addSignal(' ')">Буква</Button>
          <Button type="button" variant="outline" class="min-h-11" @click="addSignal(' / ')">Слово /</Button>
          <Button type="button" variant="ghost" class="min-h-11" :disabled="!drafts.decode" aria-label="Удалить последний знак" @click="removeSignal">⌫</Button>
        </div>

        <div class="flex flex-wrap items-center justify-between gap-2">
          <Button type="button" variant="ghost" class="min-h-11" :disabled="!drafts[mode]" @click="drafts[mode] = ''; feedback = ''">Очистить ввод</Button>
          <span class="text-xs tabular-nums text-muted-foreground">{{ drafts[mode].length }} / {{ morseInputLimit }}</span>
        </div>
      </div>

      <div class="min-w-0 space-y-4 rounded-xl border border-border bg-card p-4 sm:p-5">
        <label class="block text-sm font-medium" for="radio-output">Результат</label>
        <textarea
          id="radio-output"
          ref="outputField"
          :value="result.text"
          class="block min-h-32 w-full resize-y rounded-md border border-input bg-background p-3 font-mono text-base"
          readonly
          placeholder="Результат появится здесь"
          :aria-describedby="result.unknown.length || result.tooLong ? 'radio-error' : undefined"
        />
        <p v-if="result.unknown.length || result.tooLong" id="radio-error" class="break-words text-sm text-destructive" role="alert">
          {{ result.tooLong ? 'Сообщение слишком длинное.' : `Не распознано: ${result.unknown.slice(0, 8).join(', ')}${result.unknown.length > 8 ? '…' : ''}. Проверьте ввод.` }}
        </p>
        <div class="flex flex-wrap gap-2">
          <Button type="button" class="min-h-11" :disabled="!ready" @click="copyResult">Скопировать</Button>
          <Button type="button" variant="outline" class="min-h-11" :disabled="!ready" @click="saveEntry">Сохранить в журнал</Button>
        </div>
        <p role="status" class="min-h-5 text-sm text-muted-foreground">{{ feedback }}</p>
      </div>
    </section>

    <section class="mt-4 rounded-xl border border-border bg-card p-4 sm:p-5" aria-labelledby="radio-map-title">
      <h2 id="radio-map-title" class="mb-2 text-base font-semibold">Координаты на карте</h2>
      <p class="text-sm text-muted-foreground">Подтвердите игровые координаты X и Z в метрах. Отдельные числа и коды доступа не считаются координатами.</p>
      <div class="mt-3 flex flex-wrap items-end gap-3">
        <div class="flex flex-col gap-1">
          <label for="radio-region" class="text-sm font-medium">Регион карты</label>
          <select id="radio-region" v-model="region" class="min-h-11 rounded-md border border-input bg-background px-2 text-sm">
            <option v-for="terrain in dayzTerrains" :key="terrain.id" :value="terrain.id">{{ terrain.label }}</option>
          </select>
        </div>
        <div class="flex flex-col gap-1">
          <label for="radio-x" class="text-sm font-medium">X, м</label>
          <input id="radio-x" v-model="xField" inputmode="decimal" maxlength="10" class="min-h-11 w-24 rounded-md border border-input bg-background px-2 text-base">
        </div>
        <div class="flex flex-col gap-1">
          <label for="radio-z" class="text-sm font-medium">Z, м</label>
          <input id="radio-z" v-model="zField" inputmode="decimal" maxlength="10" class="min-h-11 w-24 rounded-md border border-input bg-background px-2 text-base">
        </div>
        <Button v-if="coordinateSuggestion" type="button" variant="outline" class="min-h-11" @click="useSuggestion">
          Подставить X/Z из сообщения
        </Button>
        <NuxtLink v-if="mapTarget" :to="mapTarget" class="inline-flex min-h-11 items-center rounded-md bg-primary px-4 font-medium text-primary-foreground focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring">
          Открыть карту ({{ coordinates?.x }}, {{ coordinates?.z }})
        </NuxtLink>
      </div>
      <p v-if="(xField || zField) && !mapTarget" class="mt-2 text-sm text-muted-foreground">Введите оба значения в пределах от 0 до {{ selectedTerrain?.size }} м.</p>
    </section>

    <section class="mt-4 rounded-xl border border-border bg-card p-4 sm:p-5" aria-labelledby="radio-history-title">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <h2 id="radio-history-title" class="text-base font-semibold">Журнал сообщений</h2>
        <Button v-if="entries.length && !confirmClear" class="min-h-11" type="button" variant="ghost" @click="confirmClear = true">Очистить журнал</Button>
      </div>
      <p class="mt-2 text-sm text-muted-foreground">Только сообщения, сохранённые вручную, остаются в этом браузере. Последние {{ radioHistoryLimit }} записей.</p>
      <div v-if="confirmClear" class="mt-3 flex flex-wrap items-center gap-2">
        <p class="mr-2 text-sm">Удалить все сохранённые сообщения?</p>
        <Button type="button" variant="destructive" class="min-h-11" @click="clearEntries">Удалить все</Button>
        <Button type="button" variant="outline" class="min-h-11" @click="confirmClear = false">Отмена</Button>
      </div>
      <p v-if="historyFeedback" role="status" class="mt-2 text-sm text-muted-foreground">{{ historyFeedback }}</p>
      <p v-if="!entries.length" class="mt-3 text-sm text-muted-foreground">Сохранённых сообщений нет.</p>
      <ul v-else class="mt-3 divide-y divide-border">
        <li v-for="(entry, index) in entries" :key="entry.savedAt + '-' + index" class="flex min-w-0 flex-wrap items-center justify-between gap-2 py-2">
          <span class="min-w-0 max-w-full break-all font-mono text-sm">{{ previewEntry(entry) }}</span>
          <Button type="button" variant="outline" class="min-h-11" :aria-label="`Открыть сообщение ${index + 1}`" @click="restoreEntry(entry)">Открыть</Button>
        </li>
      </ul>
    </section>

    <details class="mt-4 rounded-xl border border-border bg-card p-4 sm:p-5">
      <summary class="min-h-11 cursor-pointer py-2 text-sm font-medium">Таблица азбуки Морзе</summary>
      <dl class="mt-2 grid grid-cols-3 gap-x-3 gap-y-2 sm:grid-cols-6 lg:grid-cols-8">
        <div v-for="letter in alphabetOrder" :key="letter" class="min-w-0 rounded border border-border px-2 py-1 text-xs">
          <dt class="font-semibold">{{ letter }}</dt>
          <dd class="font-mono">{{ morseAlphabet[letter] }}</dd>
        </div>
      </dl>
    </details>

    <aside class="mt-4 space-y-2 text-sm text-muted-foreground" aria-label="Источники">
      <p>В Badlands по игровой рации передают сообщения азбукой Морзе. Этот инструмент переводит то, что вы записали, а не прослушивает или анализирует передачу.</p>
      <p class="flex flex-wrap gap-x-4 gap-y-2">
        <a href="https://dayz.com/article/game-update/dayz-badlands-out-now" class="underline underline-offset-4">Обзор DayZ Badlands</a>
        <a href="https://www.itu.int/rec/R-REC-M.1677-1-200910-I/en" class="underline underline-offset-4">Стандарт ITU-R M.1677-1</a>
      </p>
    </aside>
  </PageContainer>
</template>

<script setup lang="ts">
import { reactive } from 'vue'
import { dayzTerrains } from '~/utils/dayz-version'
import { convertMorse, findRadioCoordinates, morseAlphabet, morseInputLimit, parseRadioHistory, parseRadioMeters, radioHistoryLimit, type MorseMode, type RadioEntry } from '~/utils/morse'

useSeoMeta({ title: 'Декодер Морзе для DayZ Badlands', description: 'Перевод сигналов игровой рации DayZ Badlands: точки, тире и цифры, без микрофона и отправки сообщений.' })

const storageKey = 'dayz-radio-history-v1'
const alphabetOrder = [...'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', ...Object.keys(morseAlphabet).filter(letter => !/^[A-Z0-9]$/u.test(letter))]
const mode = ref<MorseMode>('decode')
const drafts = reactive<Record<MorseMode, string>>({ decode: '', encode: '' })
const region = ref<(typeof dayzTerrains)[number]['id']>('nasdara')
const feedback = ref('')
const historyFeedback = ref('')
const xField = ref('')
const zField = ref('')
const confirmClear = ref(false)
const outputField = ref<HTMLTextAreaElement | null>(null)
const entries = ref<RadioEntry[]>([])
const result = computed(() => convertMorse(drafts[mode.value], mode.value))
const ready = computed(() => !!result.value.text && !result.value.unknown.length && !result.value.tooLong)
const selectedTerrain = computed(() => dayzTerrains.find(item => item.id === region.value))
const coordinateSuggestion = computed(() => {
  if (!ready.value || !selectedTerrain.value) return null
  return findRadioCoordinates(mode.value === 'decode' ? result.value.text : drafts.encode, selectedTerrain.value.size)
})
const coordinates = computed(() => {
  if (!selectedTerrain.value) return null
  const x = parseRadioMeters(xField.value, selectedTerrain.value.size)
  const z = parseRadioMeters(zField.value, selectedTerrain.value.size)
  return x === null || z === null ? null : { x, z }
})
const mapTarget = computed(() => coordinates.value ? { path: '/map', query: { region: region.value, mode: 'schematic', x: coordinates.value.x.toString(), z: coordinates.value.z.toString(), zoom: '-2' } } : null)

function useSuggestion() {
  const match = coordinateSuggestion.value
  if (!match) return
  xField.value = String(match.x)
  zField.value = String(match.z)
}

onMounted(() => {
  try { entries.value = parseRadioHistory(localStorage.getItem(storageKey)) } catch { /* Local storage may be disabled. */ }
})
watch(() => drafts[mode.value], () => { feedback.value = '' })

function setMode(value: MorseMode) {
  mode.value = value
  feedback.value = ''
}
function addSignal(value: string) {
  if (drafts.decode.length + value.length > morseInputLimit) return
  drafts.decode += value
}
function removeSignal() {
  drafts.decode = drafts.decode.slice(0, -1)
}
async function copyResult() {
  if (!ready.value) return
  try {
    await navigator.clipboard.writeText(result.value.text)
    feedback.value = 'Результат скопирован.'
  } catch {
    outputField.value?.focus()
    outputField.value?.select()
    feedback.value = 'Результат выделен. Скопируйте его вручную.'
  }
}
function persist(next: RadioEntry[]) {
  try {
    if (next.length) localStorage.setItem(storageKey, JSON.stringify(next))
    else localStorage.removeItem(storageKey)
    entries.value = next
    return true
  } catch {
    historyFeedback.value = 'Не удалось изменить журнал в памяти браузера.'
    return false
  }
}
function saveEntry() {
  if (!ready.value) return
  const input = drafts[mode.value].trim()
  const next = [{ mode: mode.value, input, savedAt: Date.now() }, ...entries.value.filter(item => item.mode !== mode.value || item.input !== input)].slice(0, radioHistoryLimit)
  if (persist(next)) feedback.value = 'Сообщение сохранено в журнале этого браузера.'
  else feedback.value = 'Не удалось сохранить сообщение.'
}
function clearEntries() {
  if (persist([])) {
    historyFeedback.value = 'Журнал очищен.'
    confirmClear.value = false
  }
}
function restoreEntry(entry: RadioEntry) {
  setMode(entry.mode)
  drafts[entry.mode] = entry.input
  document.getElementById('radio-input')?.focus()
}
function previewEntry(entry: RadioEntry) {
  const text = entry.mode === 'decode' ? convertMorse(entry.input, 'decode').text : entry.input
  return text.length > 88 ? text.slice(0, 88) + '…' : text
}
</script>
