<template>
  <PageContainer>
    <PageHeader
      title="Справочник DayZ"
      description="Короткая памятка по стабильной версии 1.30 и дополнению Badlands."
      back-to="/"
      back-label="На главную"
    />

    <section class="grid gap-4 sm:grid-cols-2" aria-label="Изменения игры">
      <article
        v-for="topic in topics"
        :key="topic.title"
        class="rounded-xl border border-border bg-card p-5 text-card-foreground"
      >
        <h2 class="mb-2 text-lg font-semibold">{{ topic.title }}</h2>
        <p class="text-sm leading-relaxed text-muted-foreground">{{ topic.detail }}</p>
      </article>
    </section>

    <section class="mt-8 rounded-xl border border-border bg-card p-5" aria-labelledby="ce-title">
      <h2 id="ce-title" class="text-xl font-semibold">Справочник предметов · Central Economy</h2>
      <p class="mt-2 text-sm text-muted-foreground">Официальная конфигурация выбранного региона: классы предметов, категории, usage и Tier. Nominal и min — параметры CE, а не количество предметов на сервере. Отсутствие флага не означает отсутствие предмета.</p>
      <div class="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        <label class="text-sm">Регион
          <select v-model="region" class="mt-1 block w-full rounded-md border border-input bg-background p-2 text-foreground">
            <option v-for="r in dayzTerrains" :key="r.id" :value="r.id">{{ r.label }}</option>
          </select>
        </label>
        <label class="text-sm">Поиск класса
          <input v-model="query" placeholder="Например: BandageDressing" class="mt-1 block w-full rounded-md border border-input bg-background p-2" />
        </label>
        <label class="text-sm">Категория
          <select v-model="category" class="mt-1 block w-full rounded-md border border-input bg-background p-2">
            <option value="">Все категории</option><option v-for="f in categories" :key="f" :value="f">{{ f }}</option>
          </select>
        </label>
        <label class="text-sm">Usage
          <select v-model="usage" class="mt-1 block w-full rounded-md border border-input bg-background p-2">
            <option value="">Все usage</option><option v-for="f in usages" :key="f" :value="f">{{ f }}</option>
          </select>
        </label>
        <label class="text-sm">Value / Tier
          <select v-model="tier" class="mt-1 block w-full rounded-md border border-input bg-background p-2">
            <option value="">Все значения</option><option v-for="f in tiers" :key="f" :value="f">{{ f }}</option>
          </select>
        </label>
        <label class="flex items-center gap-2 text-sm"><input v-model="positive" type="checkbox" /> Только nominal &gt; 0</label>
      </div>
      <div class="mt-4 flex flex-wrap items-center justify-between gap-2 text-sm">
        <span>{{ loading ? 'Загрузка…' : `Найдено: ${filtered.length} из ${items.length}` }}</span>
        <button type="button" class="rounded-md border border-input px-3 py-2" @click="reset">Сбросить фильтры</button>
      </div>
      <p v-if="loadError" role="alert" class="mt-3 text-destructive">Не удалось загрузить справочник. <button class="underline" @click="loadItems">Повторить</button></p>
      <p v-else-if="!loading && !filtered.length" class="mt-4 text-sm text-muted-foreground">Нет предметов по текущим фильтрам.</p>
      <div v-else-if="!loading" class="mt-2 overflow-x-auto">
        <table class="w-full text-left text-sm">
          <thead><tr class="border-b border-border text-muted-foreground"><th scope="col" class="py-2">Класс / категория</th><th scope="col" class="px-2">Usage / Tier</th><th scope="col" class="px-2">Nominal / min</th></tr></thead>
          <tbody><tr v-for="item in paged" :key="item.id" class="border-b border-border">
            <td class="py-3 pr-2"><button type="button" :title="`Копировать ${item.id}`" class="break-all text-left font-mono hover:underline" @click="copyId(item.id)">{{ item.id }}</button><span class="block text-xs text-muted-foreground">{{ item.category || '—' }} · {{ item.tags.join(', ') || 'без тега' }}</span></td>
            <td class="px-2">{{ item.usages.join(', ') || '—' }}<span class="block text-xs text-muted-foreground">{{ item.values.join(', ') || '—' }}</span></td>
            <td class="px-2 whitespace-nowrap">{{ item.nominal }} / {{ item.min }}</td>
          </tr></tbody>
        </table>
      </div>
      <div v-if="!loading && filtered.length" class="mt-4 flex items-center justify-between gap-2 text-sm">
        <button type="button" :disabled="page <= 1" class="rounded-md border border-input px-3 py-2 disabled:opacity-50" @click="page--">Назад</button>
        <span>Стр. {{ page }} / {{ pages }}</span>
        <button type="button" :disabled="page >= pages" class="rounded-md border border-input px-3 py-2 disabled:opacity-50" @click="page++">Вперёд</button>
      </div>
      <p v-if="feedback" role="status" class="mt-2 text-xs text-muted-foreground">{{ feedback }}</p>
      <p class="mt-4 text-xs text-muted-foreground">Данные: <a v-if="revision" :href="`https://github.com/BohemiaInteractive/DayZ-Central-Economy/tree/${revision}`" class="underline">Bohemia Interactive · {{ revision.slice(0,7) }}</a><span v-else>Bohemia Interactive</span> · ADPL-SA. Нажмите на класс, чтобы скопировать название.</p>
    </section>
    <NuxtLink to="/radio" class="mt-4 inline-block text-sm underline underline-offset-4">Декодер радиосообщений</NuxtLink>

    <NuxtLink
      to="/map"
      class="mt-6 inline-flex min-h-11 items-center rounded-md bg-primary px-4 font-medium text-primary-foreground focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
    >
      Открыть карту регионов
    </NuxtLink>

    <aside class="mt-8 border-t border-border pt-4 text-sm text-muted-foreground" aria-label="Источники">
      <p>Steam Stable {{ dayzVersion.steamBuild }} от 15 декабря 2026 года. На консолях номера сборок могут отличаться.</p>
      <p class="mt-2 flex flex-wrap gap-x-4 gap-y-2">
        <a :href="dayzVersion.steamPatchNotes" class="underline underline-offset-4">Патчноуты Steam</a>
        <a :href="dayzVersion.badlandsOverview" class="underline underline-offset-4">Обзор Badlands</a>
        <a :href="dayzVersion.yearOverview" class="underline underline-offset-4">Итоги года Bohemia Interactive</a>
      </p>
    </aside>
  </PageContainer>
</template>

<script setup lang="ts">
import { dayzVersion, dayzTerrains } from '~/utils/dayz-version'

useSeoMeta({
  title: 'Справочник по DayZ 1.30',
  description: 'Насдара, жара, песчаные бури и восстановление построек в DayZ Badlands.',
})

interface CeItem {
  id:string; category?:string; usages:string[]; values:string[]; tags:string[]; nominal:number; min:number
}
const region=ref('chernarus')
const query=ref('')
const category=ref('')
const usage=ref('')
const tier=ref('')
const positive=ref(false)
const items=ref<CeItem[]>([])
const revision=ref('')
const loading=ref(true)
const loadError=ref(false)
const feedback=ref('')
const page=ref(1)
let request=0
const categories=computed(()=>[...new Set(items.value.map(i=>i.category).filter(Boolean))].sort())
const usages=computed(()=>[...new Set(items.value.flatMap(i=>i.usages))].sort())
const tiers=computed(()=>[...new Set(items.value.flatMap(i=>i.values))].sort())
const filtered=computed(()=>items.value.filter(i =>
  (!query.value.trim() || i.id.toLowerCase().includes(query.value.trim().toLowerCase())) &&
  (!category.value || i.category===category.value) && (!usage.value || i.usages.includes(usage.value)) &&
  (!tier.value || i.values.includes(tier.value)) && (!positive.value || i.nominal>0)))
const pages=computed(()=>Math.max(1,Math.ceil(filtered.value.length/25)))
const paged=computed(()=>filtered.value.slice((page.value-1)*25,page.value*25))
function reset(){query.value='';category.value='';usage.value='';tier.value='';positive.value=false;page.value=1}
async function loadItems(){
  const id=++request
  loading.value=true;loadError.value=false;items.value=[];revision.value=''
  try {
    const response=await fetch(`/maps/data/${region.value}-items.json`)
    if (!response.ok) throw new Error('fetch failed')
    const data=await response.json() as {revision:string;items:CeItem[]}
    if (id!==request) return
    if (!Array.isArray(data.items)) throw new Error('invalid')
    items.value=data.items;revision.value=data.revision
  } catch { if(id===request)loadError.value=true }
  finally { if(id===request)loading.value=false }
}
watch(region,()=>{category.value='';usage.value='';tier.value='';page.value=1;loadItems()})
watch([query,category,usage,tier,positive],()=>{page.value=1})
async function copyId(id:string){try{await navigator.clipboard.writeText(id);feedback.value=`Скопировано: ${id}`}catch{feedback.value='Не удалось скопировать класс.'}}
onMounted(loadItems)

const topics = [
  {
    title: 'Насдара · Badlands',
    detail: 'Пустынный регион площадью 267 км². В DayZ Helper можно переключаться между Насдарой, Чернарусью, Ливонией и Сахалом.',
  },
  {
    title: 'Жара и песчаные бури',
    detail: 'В Насдаре пригодится запас воды. В игре вода помогает охладиться и промыть глаза от песка. В Badlands появились тепловой удар, раздражение глаз и силикоз.',
  },
  {
    title: 'Восстановление построек',
    detail: 'В Насдаре можно восстанавливать отдельные здания и колодцы. Состояние объектов зависит от сервера, поэтому проверяйте их на месте.',
  },
  {
    title: 'Радио и навигация',
    detail: 'В Badlands по рации передают сообщения азбукой Морзе. В них могут быть игровые координаты и коды доступа к городским бункерам. Для записей можно использовать раздел «Заметки».',
  },
]
</script>
