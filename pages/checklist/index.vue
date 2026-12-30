<template>
  <PageContainer>
    <PageHeader
      title="Чек-лист"
      description="Списки подготовки, походов и лагеря. Сохраняются в браузере, доступны шаблоны и перенос JSON."
      back-to="/"
      back-label="На главную"
    />

    <!-- Новый список -->
    <section class="rounded-xl border border-border bg-card p-5 dark:border-primary/20 dark:shadow-glow mb-6" aria-labelledby="new-list-title">
      <h2 id="new-list-title" class="text-lg font-semibold text-foreground mb-1">Новый список</h2>
      <p class="text-sm text-muted-foreground mb-4">Создайте свой список или начните с шаблона.</p>
      <div class="flex flex-wrap gap-2">
        <Input
          v-model="newListName"
          maxlength="160"
          placeholder="Название списка"
          class="flex-1 min-w-[200px]"
          aria-label="Название нового списка"
          @keydown.enter.prevent="addList"
        />
        <Button :disabled="!newListName.trim() || lists.length >= MAX_LISTS" @click="addList">
          <Plus class="w-4 h-4 mr-2" aria-hidden="true" />
          Создать
        </Button>
      </div>
      <div class="mt-4 flex flex-wrap gap-2" role="group" aria-label="Шаблоны списков">
        <Button v-for="template in CHECKLIST_TEMPLATES" :key="template.name" variant="outline" class="min-h-11" :disabled="lists.length >= MAX_LISTS" @click="addTemplate(template)">{{ template.name }}</Button>
      </div>
      <p class="text-xs text-muted-foreground mt-2">Шаблоны — общие напоминания, не обязательные игровые нормы.</p>
    </section>

    <!-- Панель: сортировка, экспорт -->
    <div class="mb-4 flex flex-wrap items-center gap-3">
      <Label for="sort-lists" class="text-sm text-muted-foreground">Сортировка</Label>
      <Select v-model="listSort">
        <SelectTrigger id="sort-lists" class="w-[180px]">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="newest">Сначала новые</SelectItem>
          <SelectItem value="oldest">Сначала старые</SelectItem>
          <SelectItem value="name">По названию</SelectItem>
        </SelectContent>
      </Select>
      <Button variant="outline" class="min-h-11" :disabled="!lists.length" @click="exportTxt">TXT</Button>
      <Button variant="outline" class="min-h-11" :disabled="!lists.length" @click="exportJson">JSON</Button>
      <Button variant="outline" class="min-h-11" @click="importInput?.click()">Импорт JSON</Button>
      <input ref="importInput" type="file" accept=".json,application/json" class="sr-only" aria-label="Выбрать файл JSON" @change="importJson" />
      <Input v-model="search" placeholder="Поиск по спискам и пунктам" aria-label="Поиск по спискам и пунктам" class="flex-1 min-w-[180px]" />
      <label class="inline-flex items-center gap-2 min-h-11 text-sm"><input v-model="onlyUnchecked" type="checkbox" class="h-5 w-5 accent-primary" /> Только незавершённые</label>
    </div>
    <p v-if="message" class="mb-4 text-sm text-primary" role="status">{{ message }}</p>
    <p v-if="error" class="mb-4 text-sm text-destructive" role="alert">{{ error }}</p>
    <div v-if="undo" class="mb-4 flex items-center gap-2 rounded-lg border border-border p-3">
      <span class="text-sm">{{ undo.label }}</span>
      <Button class="min-h-11" variant="outline" @click="undoDelete">Отменить</Button>
    </div>

    <!-- Списки -->
    <div v-if="lists.length" class="space-y-4">
      <h2 class="text-lg font-semibold text-foreground">
        Мои списки
        <span class="text-muted-foreground font-normal">({{ sortedLists.length }})</span>
      </h2>

      <p v-if="!sortedLists.length" class="text-sm text-muted-foreground">Нет подходящих списков.</p>
      <article
        v-for="list in sortedLists"
        :key="list.id"
        class="rounded-xl border border-border bg-card p-5 dark:border-primary/20 dark:shadow-glow"
      >
        <div class="flex items-center justify-between gap-2 mb-4">
          <div class="flex-1 min-w-0">
            <input
              v-if="editingListId === list.id"
              data-checklist-edit="list"
              v-model="editingListName"
              type="text"
              class="w-full text-lg font-semibold bg-transparent border-b border-primary rounded-none px-0 py-0.5 focus-visible:outline-none focus-visible:ring-0"
              maxlength="160" aria-label="Название списка"
              @keydown.enter="saveListName(list.id)"
              @keydown.escape="cancelEditListName"
              @blur="saveListName(list.id)"
            />
            <h3
              v-else
              class="text-lg font-semibold text-foreground break-words cursor-pointer hover:text-primary transition-colors"
              @click="startEditListName(list)"
            >
              {{ list.name }}
            </h3>
          </div>
          <div class="flex items-center gap-1 shrink-0">
            <Button
              variant="ghost"
              size="icon"
              class="h-11 w-11"
              title="Переименовать"
              aria-label="Переименовать список"
              @click="startEditListName(list)"
            >
              <Pencil class="w-4 h-4" />
            </Button>
            <Button variant="ghost" size="icon" class="h-11 w-11" title="Повторить список" aria-label="Повторить список" :disabled="lists.length >= MAX_LISTS" @click="copyList(list)">
              <Copy class="w-4 h-4" />
            </Button>
            <Button
              variant="ghost"
              size="icon"
              class="h-11 w-11 text-destructive hover:text-destructive"
              title="Удалить список"
              aria-label="Удалить список"
              @click="deleteList(list.id)"
            >
              <Trash2 class="w-4 h-4" />
            </Button>
          </div>
        </div>

        <!-- Добавить пункт -->
        <div class="flex gap-2 mb-4">
          <Input
            :model-value="getNewItemText(list.id)"
            placeholder="Добавить пункт..."
            maxlength="500"
            class="flex-1 min-w-0"
            aria-label="Текст нового пункта"
            @update:model-value="(val: string) => setNewItemText(list.id, val)"
            @keydown.enter.prevent="addItem(list.id)"
          />
          <Button class="min-h-11" :disabled="!getNewItemText(list.id).trim() || list.items.length >= MAX_ITEMS" aria-label="Добавить пункт" @click="addItem(list.id)">
            <Plus class="w-4 h-4" aria-hidden="true" />
          </Button>
        </div>

        <!-- Пункты -->
        <ul v-if="visibleItems(list).length" class="space-y-1" role="list">
          <li
            v-for="item in visibleItems(list)"
            :key="item.id"
            class="flex items-center gap-1 sm:gap-3 group py-1.5 rounded-md hover:bg-muted/50"
          >
            <input
              :id="`check-${list.id}-${item.id}`"
              type="checkbox"
              :checked="item.checked"
              class="h-6 w-6 shrink-0 accent-primary rounded border-input text-primary focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              :aria-label="item.text"
              @change="toggleItem(list.id, item.id)"
            />
            <template v-if="editingItemId === item.id && editingItemListId === list.id">
              <input
                data-checklist-edit="item"
                v-model="editingItemText"
                type="text"
                class="flex-1 min-w-0 rounded-md border border-input bg-background px-2 py-1 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                maxlength="500" aria-label="Редактировать текст"
                @keydown.enter="saveItemEdit(list.id)"
                @keydown.escape="cancelEditItem"
                @blur="saveItemEdit(list.id)"
              />
            </template>
            <label
              v-else
              :for="`check-${list.id}-${item.id}`"
              :class="item.checked ? 'line-through text-muted-foreground' : 'text-foreground'"
              class="flex-1 min-w-0 cursor-pointer break-words py-3"
              @dblclick="startEditItem(list.id, item)"
            >
              {{ item.text }}
            </label>
            <Button variant="ghost" size="icon" class="h-11 w-11 shrink-0" :aria-label="'Редактировать: ' + item.text" @click="startEditItem(list.id,item)"><Pencil class="w-4 h-4" /></Button>
            <Button
              variant="ghost"
              size="icon"
              class="h-11 w-11 shrink-0 text-muted-foreground hover:text-destructive"
              title="Удалить пункт"
              :aria-label="`Удалить пункт: ${item.text}`"
              @click="deleteItem(list.id, item.id)"
            >
              <X class="w-3.5 h-3.5" />
            </Button>
          </li>
        </ul>
        <p v-else class="text-sm text-muted-foreground py-2">{{ list.items.length ? "Нет пунктов по выбранному фильтру." : "Пока пусто. Добавьте первый пункт выше." }}</p>

        <!-- Прогресс и действия -->
        <div v-if="list.items.length" class="mt-4 pt-3 border-t border-border flex flex-wrap items-center justify-between gap-2">
          <div class="flex-1 min-w-[100px]">
            <span class="text-xs text-muted-foreground">{{ list.items.filter(i => i.checked).length }} / {{ list.items.length }}</span>
            <progress class="w-full h-2 accent-primary block" :value="list.items.filter(i => i.checked).length" :max="list.items.length" :aria-label="'Прогресс '+list.name" />
          </div>
          <Button
            v-if="list.items.some(i => i.checked)"
            variant="ghost"
            class="text-muted-foreground min-h-11"
            @click="uncheckAll(list.id)"
          >
            Снять все галочки
          </Button>
        </div>
      </article>
    </div>

    <EmptyState
      v-else
      :icon="ListChecks"
      title="Нет списков"
      description="Создайте первый список выше — например, «Рейд» или «Что нужно для базы»."
    />
  </PageContainer>
</template>

<script setup lang="ts">
import type { Checklist } from '~/types/checklist'
import { ref, computed, onMounted, watch, nextTick } from 'vue'
import { Plus, Trash2, X, ListChecks, Pencil, Copy } from 'lucide-vue-next'
import { Button } from '~/components/ui/button'
import { Input } from '~/components/ui/input'
import { Label } from '~/components/ui/label'
import { Select, SelectTrigger, SelectValue, SelectContent, SelectItem } from '~/components/ui/select'

definePageMeta({ layout: 'default' })

useSeoMeta({
  title: 'Чек-лист',
  description: 'Списки на рейд и базу: отмечайте вещи и не забудьте ничего важного.'
})

import { CHECKLIST_TEMPLATES, MAX_ITEMS, MAX_LISTS, MAX_IMPORT_BYTES, parseChecklist, mergeChecklists } from '~/utils/checklist-storage'
const STORAGE_KEY = 'dayz-checklist'
const importInput = ref<HTMLInputElement | null>(null)
const search = ref('')
const onlyUnchecked = ref(false)
const message = ref('')
const error = ref('')
const undo = ref<{ label: string; restore: () => void } | null>(null)
let loaded = false
const lists = ref<Checklist[]>([])
const newListName = ref('')
const newItemText = ref<Record<string, string>>({})
const listSort = ref<'newest' | 'oldest' | 'name'>('newest')
const editingListId = ref<string | null>(null)
const editingListName = ref('')
const editingItemId = ref<string | null>(null)
const editingItemText = ref('')
const editingItemListId = ref<string | null>(null)

function uid () {
  return crypto.randomUUID?.() ?? String(Date.now() + Math.random())
}

function load () {
  if (import.meta.client && typeof localStorage !== 'undefined') {
    try {
      const raw = localStorage.getItem(STORAGE_KEY)
      lists.value = raw ? parseChecklist(raw) : []
      loaded = true
    } catch {
      error.value = 'Не удалось прочитать сохранённые списки. Оригинальные данные не изменены.'
    }
  }
}

function save () {
  if (!import.meta.client || !loaded) return
  try { localStorage.setItem(STORAGE_KEY, JSON.stringify(lists.value)); error.value = '' }
  catch { error.value = 'Не удалось сохранить списки в браузере.' }
}

watch(lists, () => save(), { deep: true })

const sortedLists = computed(() => {
  const list = [...lists.value]
  if (listSort.value === 'newest') {
    list.sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime())
  } else if (listSort.value === 'oldest') {
    list.sort((a, b) => new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime())
  } else {
    list.sort((a, b) => a.name.localeCompare(b.name))
  }
  const query = search.value.trim().toLocaleLowerCase()
  return list.filter(l => (!onlyUnchecked.value || l.items.some(i => !i.checked)) &&
    (!query || l.name.toLocaleLowerCase().includes(query) || l.items.some(i => i.text.toLocaleLowerCase().includes(query))))
})
function visibleItems(list: Checklist) {
  const query = search.value.trim().toLocaleLowerCase()
  return list.items.filter(i => (!onlyUnchecked.value || !i.checked) &&
    (!query || list.name.toLocaleLowerCase().includes(query) || i.text.toLocaleLowerCase().includes(query)))
}
function addTemplate(template: typeof CHECKLIST_TEMPLATES[number]) {
  if (lists.value.length >= MAX_LISTS) return
  lists.value.unshift({ id: uid(), name: template.name, createdAt: new Date().toISOString(), items: template.items.map(text => ({ id: uid(), text, checked: false })) })
}
function copyList(list: Checklist) {
  if (lists.value.length >= MAX_LISTS) return
  lists.value.unshift({ id: uid(), name: list.name, createdAt: new Date().toISOString(), items: list.items.map(i => ({ ...i, id: uid(), checked: false })) })
}
function undoDelete() { undo.value?.restore(); undo.value = null }
async function importJson(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file) return
  message.value = ''; error.value = ''
  if (!loaded) { error.value = 'Хранилище недоступно; импорт отменён.'; return }
  try {
    if (file.size > MAX_IMPORT_BYTES) throw new Error('Файл слишком большой.')
    const result = mergeChecklists(lists.value, parseChecklist(await file.text()), uid)
    // Commit once, before changing the UI, to preserve existing data if storage writes fail.
    localStorage.setItem(STORAGE_KEY, JSON.stringify(result.lists))
    lists.value = result.lists
    message.value = 'Импортировано: ' + result.added + '. Повторы пропущены: ' + result.skipped + '.'
  } catch (e) { error.value = 'Импорт отменён. ' + (e instanceof Error ? e.message : 'Некорректный файл.') }
}

function getNewItemText (listId: string) {
  return newItemText.value[listId] ?? ''
}

function setNewItemText (listId: string, val: string) {
  newItemText.value = { ...newItemText.value, [listId]: val }
}

function addList () {
  const name = newListName.value.trim()
  if (!name || name.length > 160 || lists.value.length >= MAX_LISTS) return
  lists.value = [
    { id: uid(), name, items: [], createdAt: new Date().toISOString() },
    ...lists.value
  ]
  newListName.value = ''
}

function deleteList (listId: string) {
  const list = lists.value.find(l => l.id === listId)
  if (!list) return
  lists.value = lists.value.filter(l => l.id !== listId)
  undo.value = { label: 'Список удалён.', restore: () => { if (!lists.value.some(l => l.id === listId) && lists.value.length < MAX_LISTS) lists.value.push(list) } }
}

function startEditListName (list: Checklist) {
  editingListId.value = list.id
  editingListName.value = list.name
  nextTick(() => document.querySelector<HTMLInputElement>('[data-checklist-edit=list]')?.focus())
}

function cancelEditListName () {
  editingListId.value = null
}

function saveListName (listId: string) {
  const name = editingListName.value.trim()
  if (name && name.length <= 160 && editingListId.value === listId) {
    const list = lists.value.find(l => l.id === listId)
    if (list) list.name = name
  }
  editingListId.value = null
}

function addItem (listId: string) {
  const list = lists.value.find(l => l.id === listId)
  const text = getNewItemText(listId).trim()
  if (!list || !text || text.length > 500 || list.items.length >= MAX_ITEMS) return
  list.items.push({ id: uid(), text, checked: false })
  setNewItemText(listId, '')
}

function toggleItem (listId: string, itemId: string) {
  const list = lists.value.find(l => l.id === listId)
  const item = list?.items.find(i => i.id === itemId)
  if (item) item.checked = !item.checked
}

function deleteItem (listId: string, itemId: string) {
  const list = lists.value.find(l => l.id === listId)
  if (!list) return
  const index = list.items.findIndex(i => i.id === itemId)
  if (index < 0) return
  const removed = list.items.splice(index, 1)[0]
  if (!removed) return
  undo.value = { label: 'Пункт удалён.', restore: () => { const current = lists.value.find(l => l.id === listId); if (current && current.items.length < MAX_ITEMS) current.items.splice(index, 0, removed) } }
}

function uncheckAll (listId: string) {
  const list = lists.value.find(l => l.id === listId)
  if (list) list.items.forEach(i => { i.checked = false })
}

function startEditItem (listId: string, item: { id: string; text: string }) {
  editingItemListId.value = listId
  editingItemId.value = item.id
  editingItemText.value = item.text
  nextTick(() => document.querySelector<HTMLInputElement>('[data-checklist-edit=item]')?.focus())
}

function cancelEditItem () {
  editingItemId.value = null
  editingItemListId.value = null
}

function saveItemEdit (listId: string) {
  const text = editingItemText.value.trim()
  const list = lists.value.find(l => l.id === listId)
  const item = list?.items.find(i => i.id === editingItemId.value)
  if (item && text && text.length <= 500) item.text = text
  editingItemId.value = null
  editingItemListId.value = null
}

function exportTxt () {
  const lines = lists.value.map(list => {
    const header = `${list.name}\n${'─'.repeat(list.name.length)}`
    const items = list.items.map(i => (i.checked ? '[x] ' : '[ ] ') + i.text)
    return `${header}\n${items.join('\n')}`
  })
  const blob = new Blob([lines.join('\n\n')], { type: 'text/plain' })
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = 'dayz-checklist.txt'
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 1000)
}

function exportJson () {
  const data = JSON.stringify(lists.value, null, 2)
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([data], { type: 'application/json' }))
  a.download = 'dayz-checklist.json'
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 1000)
}

onMounted(load)
</script>
