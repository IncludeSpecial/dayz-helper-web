<template>
  <Teleport to="body">
    <dialog ref="dialog" class="tool-dialog" aria-labelledby="tool-search-heading" @close="onClosed" @cancel="onCancel" @keydown.esc.capture.prevent.stop="closeSearch" @click="onDialogClick">
      <div class="tool-dialog__body">
        <div class="flex items-start justify-between gap-3">
          <div><p class="field-kicker">ПОЛЕВОЙ ТЕРМИНАЛ</p><h2 id="tool-search-heading" class="mt-1 text-xl font-bold">Поиск инструментов</h2></div>
          <button type="button" class="workspace-icon" aria-label="Закрыть поиск" @click="closeSearch"><X class="h-5 w-5" aria-hidden="true" /></button>
        </div>
        <div class="tool-dialog__input">
          <Search class="h-5 w-5 shrink-0 text-muted-foreground" aria-hidden="true" />
          <input ref="input" v-model="query" type="search" role="combobox" aria-label="Найти инструмент" placeholder="Например, координаты, Морзе, таймер" aria-autocomplete="list" aria-controls="tool-search-results" :aria-expanded="results.length > 0" :aria-activedescendant="results.length ? 'tool-result-' + active : undefined" @keydown.down.prevent="move(1)" @keydown.up.prevent="move(-1)" @keydown.enter.prevent="selectActive" />
        </div>
        <p class="text-xs text-muted-foreground" aria-live="polite">{{ results.length ? 'Найдено: ' + results.length : 'Ничего не найдено. Попробуйте другое название.' }}</p>
        <ul v-if="results.length" id="tool-search-results" class="tool-dialog__results" role="listbox" aria-label="Инструменты">
          <li v-for="(tool,index) in results" :id="'tool-result-' + index" :key="tool.path" role="option" :aria-selected="active === index">
            <button type="button" tabindex="-1" class="tool-dialog__row" :class="{ 'is-active': active === index }" @pointermove="active = index" @click="select(tool.path)">
              <ToolIcon :name="tool.icon" class="h-5 w-5 shrink-0 text-primary" /><span class="min-w-0 flex-1 text-left"><strong class="block text-sm">{{ tool.title }}</strong><span class="block text-xs text-muted-foreground">{{ tool.description }}</span></span><ArrowRight class="h-4 w-4 shrink-0 text-primary" aria-hidden="true" />
            </button>
          </li>
        </ul>
        <p class="tool-dialog__hint"><kbd>↑</kbd> <kbd>↓</kbd> Выбрать <kbd>Enter</kbd> Открыть <kbd>Esc</kbd> Закрыть</p>
      </div>
    </dialog>
  </Teleport>
</template>

<script setup lang="ts">
import { ArrowRight, Search, X } from 'lucide-vue-next'
import { searchTools, toolForPath } from '~/utils/tool-catalog'
const { commandOpen, favorites, recent } = useToolWorkspace()
const router = useRouter()
const dialog = ref<HTMLDialogElement | null>(null)
const input = ref<HTMLInputElement | null>(null)
const query = ref('')
const active = ref(0)
let opener: HTMLElement | null = null
const results = computed(() => {
  if (query.value.trim()) return searchTools(query.value)
  const order = [...new Set([...favorites.value, ...recent.value])]
  return [...order.flatMap(path => { const tool = toolForPath(path); return tool ? [tool] : [] }), ...searchTools('').filter(tool => !order.includes(tool.path))]
})
watch(query, () => { active.value = 0 })
watch(commandOpen, async open => {
  if (!open) { if (dialog.value?.open) dialog.value.close(); return }
  if (!dialog.value || dialog.value.open) return
  opener = document.activeElement instanceof HTMLElement ? document.activeElement : null
  query.value = ''
  active.value = 0
  dialog.value.showModal()
  await nextTick()
  input.value?.focus()
})
function closeSearch() { commandOpen.value = false; if (dialog.value?.open) dialog.value.close() }
function onClosed() { commandOpen.value = false; if (opener?.isConnected) opener.focus(); opener = null }
function onCancel() { commandOpen.value = false }
function onDialogClick(event: MouseEvent) { if (event.target === dialog.value) closeSearch() }
function move(direction: number) {
  if (!results.value.length) return
  active.value = (active.value + direction + results.value.length) % results.value.length
  nextTick(() => document.getElementById('tool-result-' + active.value)?.scrollIntoView({ block: 'nearest' }))
}
async function select(path: string) {
  closeSearch()
  if (router.currentRoute.value.path !== path) await router.push(path)
}
function selectActive() { const selected = results.value[active.value]; if (selected) select(selected.path) }
function keyboard(event: KeyboardEvent) {
  if ((event.ctrlKey || event.metaKey) && event.key.toLocaleLowerCase() === 'k' && !event.repeat) { event.preventDefault(); commandOpen.value ? closeSearch() : (commandOpen.value = true) }
}
onMounted(() => document.addEventListener('keydown', keyboard))
onBeforeUnmount(() => document.removeEventListener('keydown', keyboard))
</script>
<style scoped>
.tool-dialog { color:hsl(var(--foreground));background:hsl(var(--card));border:1px solid hsl(var(--border));max-width:42rem;width:calc(100% - 2rem);padding:0;margin:auto;max-height:calc(100dvh - 2rem);overflow:auto;box-shadow:0 12px 50px #0008; }
.tool-dialog::backdrop { background:#0b0d0bd0; }
.tool-dialog__body { display:grid;gap:.8rem;padding:1rem; }
.tool-dialog__input { display:flex;gap:.6rem;align-items:center;border:1px solid hsl(var(--input));padding:0 .7rem; }
.tool-dialog__input:focus-within { outline:2px solid hsl(var(--ring));outline-offset:2px; }
.tool-dialog__input input { min-width:0;width:100%;height:46px;background:transparent;outline:none!important;box-shadow:none!important;font-size:16px; }
.tool-dialog__results { max-height:min(50dvh,420px);overflow-y:auto; }
.tool-dialog__row { display:flex;align-items:center;gap:.75rem;min-height:56px;width:100%;padding:.55rem .65rem;border-bottom:1px solid hsl(var(--border)); }
.tool-dialog__row.is-active { background:hsl(var(--muted));box-shadow:inset 3px 0 hsl(var(--primary)); }
.tool-dialog__hint { color:hsl(var(--muted-foreground));font-size:.75rem;display:flex;align-items:center;gap:.4rem;flex-wrap:wrap; }
.tool-dialog__hint kbd { border:1px solid hsl(var(--border));padding:.1rem .25rem; }
@media(max-width:640px) { .tool-dialog { width:calc(100% - 1rem);max-height:calc(100dvh - 1rem); } .tool-dialog__hint { display:none; } }
</style>
