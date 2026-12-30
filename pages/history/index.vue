<template>
  <PageContainer>
    <PageHeader
      title="История паролей"
      description="Пароли за выбранный период или всё время. Фильтр, сортировка и экспорт."
      back-to="/"
      back-label="На главную"
    />

    <p v-if="storageError" role="alert" class="mb-4 rounded-lg border border-destructive/40 p-3 text-sm text-destructive">{{ storageError }}</p>
    <p v-if="feedback" role="status" class="mb-3 text-sm">{{ feedback }}</p>
    <div class="mb-4 flex flex-wrap items-center gap-2">
      <input ref="importInput" type="file" accept=".json,application/json" class="hidden" @change="importJson" />
      <Button variant="outline" size="sm" @click="importInput?.click()">Восстановить JSON</Button>
      <Button variant="outline" size="sm" :disabled="!history.length" @click="downloadJson">Резервная копия всей истории</Button>
      <span class="text-xs text-muted-foreground">JSON содержит коды в открытом виде.</span>
    </div>
    <template v-if="history.length">
      <!-- Панель фильтров -->
      <div class="rounded-xl border border-border bg-card p-5 dark:border-primary/20 mb-6">
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div>
            <Label for="date-range" class="text-muted-foreground text-sm">Период</Label>
            <Select v-model="dateRangeDays" @update:model-value="page = 1">
              <SelectTrigger id="date-range" class="mt-1.5">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem :value="7">Последние 7 дней</SelectItem>
                <SelectItem :value="14">Последние 14 дней</SelectItem>
                <SelectItem :value="30">Последние 30 дней</SelectItem>
                <SelectItem :value="0">Всё время</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div>
            <Label for="filter-source" class="text-muted-foreground text-sm">Поиск по коду или подписи</Label>
            <Input
              id="filter-source"
              :value="filterSource"
              @input="onFilterInput"
              placeholder="Например: дверь или 0123"
              class="mt-1.5"
            />
          </div>
          <div>
            <Label for="sort-by" class="text-muted-foreground text-sm">Сортировка</Label>
            <Select v-model="sortBy">
              <SelectTrigger id="sort-by" class="mt-1.5">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="date">По дате</SelectItem>
                <SelectItem value="password">По паролю</SelectItem>
                <SelectItem value="source">По источнику</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div>
            <Label for="sort-dir" class="text-muted-foreground text-sm">Порядок</Label>
            <Select v-model="sortDir">
              <SelectTrigger id="sort-dir" class="mt-1.5">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="desc">По убыванию</SelectItem>
                <SelectItem value="asc">По возрастанию</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </div>

        <div class="mt-4 flex flex-wrap items-center justify-between gap-3 text-sm text-muted-foreground">
          <span>Показано: {{ pagedEntries.length }} из {{ filteredEntries.length }} (всего {{ allEntries.length }})</span>
          <div class="flex flex-wrap gap-2" role="toolbar" aria-label="Действия с историей">
            <Button size="sm" variant="outline" @click="clearOld">Удалить старше 30 дней</Button>
            <Button size="sm" variant="outline" @click="clearAll">Очистить всё</Button>
            <Button size="sm" variant="outline" @click="downloadCsv" :disabled="!filteredEntries.length">CSV · выборка</Button>
          </div>
        </div>
      </div>

      <!-- Таблица -->
      <div class="rounded-xl border border-border bg-card overflow-hidden dark:border-primary/20">
        <div class="overflow-x-auto max-h-[65vh]">
          <Table class="min-w-[600px] text-sm">
            <TableHeader class="sticky top-0 bg-muted/95 dark:bg-card z-10 border-b border-border">
              <TableRow>
                <TableHead class="w-12">№</TableHead>
                <TableHead>Пароль</TableHead>
                <TableHead class="max-w-[200px]">Источник</TableHead>
                <TableHead class="whitespace-nowrap">Дата</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              <TableRow v-if="!pagedEntries.length"><TableCell colspan="4" class="py-8 text-center text-muted-foreground">Нет записей в выбранном периоде. Попробуйте «Всё время».</TableCell></TableRow>
              <TableRow v-for="(item, index) in pagedEntries" :key="item.date + '-' + index">
                <TableCell class="text-muted-foreground">{{ (page - 1) * pageSize + index + 1 }}</TableCell>
                <TableCell class="font-mono break-all">{{ item.password }}</TableCell>
                <TableCell class="truncate max-w-[200px]" :title="item.source || '—'">{{ item.source || '—' }}</TableCell>
                <TableCell class="text-muted-foreground whitespace-nowrap">{{ item.date ? formatDate(item.date) : 'Без даты' }}</TableCell>
              </TableRow>
            </TableBody>
          </Table>
        </div>

        <!-- Пагинация -->
        <div class="flex flex-col sm:flex-row items-center justify-between gap-3 px-4 py-3 border-t border-border bg-muted/20 text-sm">
          <div class="flex items-center gap-2">
            <Label for="page-size" class="text-muted-foreground text-xs">На странице</Label>
            <Select v-model="pageSize">
              <SelectTrigger id="page-size" class="w-[72px] h-8">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem :value="10">10</SelectItem>
                <SelectItem :value="25">25</SelectItem>
                <SelectItem :value="50">50</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div class="flex items-center gap-2">
            <span class="text-muted-foreground">Стр. {{ page }} из {{ totalPages }}</span>
            <Button size="sm" variant="outline" class="h-8" :disabled="page <= 1" @click="prevPage">Назад</Button>
            <Button size="sm" variant="outline" class="h-8" :disabled="page >= totalPages" @click="nextPage">Вперёд</Button>
          </div>
        </div>
      </div>
    </template>

    <EmptyState
      v-else
      :icon="KeyRound"
      title="История пуста"
      description="Сгенерируйте пароли в разделе «Генератор» — они появятся здесь."
    >
      <Button as-child>
        <NuxtLink to="/generator">Перейти в генератор</NuxtLink>
      </Button>
    </EmptyState>
  </PageContainer>
</template>

<script setup lang="ts">
import { ref, onMounted, computed, watch } from 'vue'
import { backup, csvCell, downloadText, mergePasswords, parsePasswords, readBackup } from '~/utils/personal-data'
import { KeyRound } from 'lucide-vue-next'
import { Button } from '~/components/ui/button'
import { Input } from '~/components/ui/input'
import { Label } from '~/components/ui/label'
import { Select, SelectTrigger, SelectValue, SelectContent, SelectItem } from '~/components/ui/select'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '~/components/ui/table'

useSeoMeta({
  title: 'История паролей',
  description: 'Последние 7–30 дней сгенерированных паролей с фильтрами и экспортом.'
})

const { history, storageError, load, saveHistory } = usePasswordStorage()

const filterSource = ref('')
const dateRangeDays = ref<0 | 7 | 14 | 30>(30)
const importInput = ref<HTMLInputElement | null>(null)
const feedback = ref('')
const sortBy = ref<'date' | 'password' | 'source'>('date')
const sortDir = ref<'asc' | 'desc'>('desc')
const page = ref(1)
const pageSize = ref(25)
let filterTimer: number | undefined

onMounted(load)

const allEntries = computed(() => {
  const now = Date.now()
  const maxDays = dateRangeDays.value
  return history.value.filter(item => {
    if (!maxDays) return true
    if (!item.date) return false
    const d = new Date(item.date).getTime()
    return (now - d) / (1000 * 60 * 60 * 24) <= maxDays
  })
})

const formatDate = (dateStr: string) => new Date(dateStr).toLocaleString()

function onFilterInput (e: Event) {
  const val = (e.target as HTMLInputElement).value
  if (filterTimer) window.clearTimeout(filterTimer)
  filterTimer = window.setTimeout(() => {
    filterSource.value = val
    page.value = 1
  }, 250)
}

const filteredEntries = computed(() => {
  let list = allEntries.value.filter(item =>
    !filterSource.value || (item.source || '').toLowerCase().includes(filterSource.value.toLowerCase()) || item.password.includes(filterSource.value.trim())
  )
  const key = sortBy.value
  list = [...list].sort((a, b) =>
    String(a[key as keyof typeof a] ?? '').localeCompare(String(b[key as keyof typeof b] ?? ''))
  )
  if (sortDir.value === 'desc') list.reverse()
  return list
})

const totalPages = computed(() => Math.max(1, Math.ceil(filteredEntries.value.length / pageSize.value)))

watch([filteredEntries,pageSize], () => { page.value = Math.min(page.value,totalPages.value) })

const pagedEntries = computed(() => {
  const start = (page.value - 1) * pageSize.value
  return filteredEntries.value.slice(start, start + pageSize.value)
})

function prevPage () {
  if (page.value > 1) page.value -= 1
}
function nextPage () {
  if (page.value < totalPages.value) page.value += 1
}

function clearAll () {
  if (confirm('Очистить всю историю?')) saveHistory([])
}

function clearOld () {
  if (!confirm('Удалить записи старше 30 дней? Записи без даты останутся.')) return
  const now = Date.now()
  const kept = history.value.filter(item => {
    if (!item.date) return true
    const d = new Date(item.date).getTime()
    return (now - d) / (1000 * 60 * 60 * 24) <= 30
  })
  saveHistory(kept)
}

function downloadCsv () {
  const header = ['№', 'Пароль', 'Источник', 'Дата']
  const rows = filteredEntries.value.map((p, i) =>
    [String(i + 1), p.password, p.source || '—', p.date ? formatDate(p.date) : '']
  )
  const csv = [header, ...rows]
    .map(r => r.map(csvCell).join(','))
    .join('\n')
  downloadText(csv, 'dayz-passwords-history.csv', 'text/csv')
}
function downloadJson () {
  downloadText(backup('dayz-passwords',history.value),'dayz-passwords-history.json','application/json')
}
async function importJson(event:Event) {
  const input=event.target as HTMLInputElement
  const file=input.files?.[0]
  if (!file) return
  try {
    const merged=mergePasswords(history.value,parsePasswords(await readBackup(file)))
    feedback.value=`Добавлено: ${merged.length-history.value.length}. Дубликаты пропущены.`
    saveHistory(merged)
    dateRangeDays.value=0
  } catch { feedback.value='Неверный формат JSON. История не изменена.' }
  finally { input.value='' }
}
</script>
