<template>
  <PageContainer size="wide">
    <PageHeader title="Рецепты и ремонт" description="Полевой справочник проверенных бытовых рецептов DayZ. Ищите по результату, исходному предмету или игровому классу." back-to="/" back-label="На главную" />
    <div v-if="!catalog" role="alert" class="rounded-md border border-destructive bg-card p-4 text-sm">
      Проверенные данные рецептов не загрузились. Не показываем непроверенные сведения.
    </div>
    <template v-else>
      <section class="craft-source" aria-label="Версия игрового справочника">
        <div>
          <p class="field-kicker">ПРОВЕРЕНО ПО ИСХОДНОМУ КОДУ ИГРЫ</p>
          <p class="mt-1 text-lg font-bold">DayZ {{ catalog.gameBuild }} <span class="text-sm font-normal text-muted-foreground">· {{ catalog.recipes.length }} записей</span></p>
          <p class="mt-2 text-sm text-muted-foreground">Выборка рецептов и ремонта из официальных скриптов, а не полный список игры. Показаны только проверенные типы и безопасные примеры, не все возможные альтернативы; серверы и моды могут менять условия.</p>
        </div>
        <a :href="catalog.sourceUrl" target="_blank" rel="noopener noreferrer" class="craft-source-link"><FileCode2 class="h-4 w-4" aria-hidden="true" /> Исходный код</a>
      </section>
      <section v-if="directRecipe" class="craft-toolbar" aria-label="Рецепт по ссылке">
        <p>Открыт точный рецепт из справочника.</p>
        <NuxtLink to="/craft" class="craft-reset">Все рецепты</NuxtLink>
      </section>
      <p v-else-if="recipeParameter !== undefined" class="my-4 text-sm text-muted-foreground" role="status">Рецепт по этой ссылке не найден. Показан обычный справочник.</p>
      <section v-if="!directRecipe" class="craft-toolbar" aria-label="Фильтры справочника">
        <label class="craft-label" for="craft-search">Название, результат или ингредиент
          <span class="craft-search-field"><Search class="h-5 w-5 shrink-0 text-muted-foreground" aria-hidden="true" /><input id="craft-search" v-model="query" type="search" maxlength="160" placeholder="Например, игровой класс предмета…" /></span>
        </label>
        <label class="craft-label" for="craft-category">Категория
          <select id="craft-category" v-model="category" aria-label="Категория" class="craft-select"><option value="">Все категории</option><option v-for="entry in availableCategories" :key="entry[0]" :value="entry[0]">{{ entry[1] }} ({{ categoryCounts[entry[0]] }})</option></select>
        </label>
        <button type="button" class="craft-toggle" :aria-pressed="favoritesOnly" @click="favoritesOnly = !favoritesOnly"><Star :class="['h-5 w-5', favoritesOnly ? 'fill-current' : '']" aria-hidden="true" /> Только избранное <span v-if="ready" class="craft-count">{{ favorites.length }}</span></button>
        <button v-if="query || category || favoritesOnly" type="button" class="craft-reset" @click="resetFilters">Сбросить</button>
      </section>
      <section class="craft-toolbar craft-lookup-toolbar" aria-label="Поиск ингредиентов на карте">
        <label class="craft-label" for="ingredient-region">Регион для справочника CE
          <select id="ingredient-region" v-model="ingredientRegion" class="craft-select"><option value="">Выберите регион</option><option v-for="terrain in dayzTerrains" :key="terrain.id" :value="terrain.id">{{ terrain.label }}</option></select>
        </label>
        <p class="craft-lookup-note text-sm text-muted-foreground">Новая вкладка · точные классы. Потенциальные категории CE, не наличие лута.</p>
      </section>
      <p class="my-4 text-sm text-muted-foreground" role="status">Найдено: {{ displayed.length }} из {{ catalog.recipes.length }}. Избранное остаётся только в этом браузере.</p>
      <p v-if="!storageAvailable" role="status" class="mb-4 text-sm text-amber-500">Браузер ограничил локальное хранилище; избранное может не сохраниться после закрытия.</p>
      <div v-if="!displayed.length" class="rounded-md border border-dashed border-border p-8 text-center">
        <Search class="mx-auto mb-2 h-7 w-7 text-muted-foreground" aria-hidden="true" />
        <p class="font-semibold">{{ favoritesOnly ? 'Нет избранных рецептов по этому запросу' : 'Рецепты не найдены' }}</p>
        <p class="mt-2 text-sm text-muted-foreground">Попробуйте другое название, ингредиент или категорию.</p>
        <button type="button" class="craft-reset mt-4" @click="resetFilters">Показать все</button>
      </div>
      <div v-else class="grid gap-4 lg:grid-cols-2" aria-label="Рецепты">
        <article v-for="recipe in displayed" :key="recipe.id" :id="'recipe-' + recipe.id" :tabindex="directRecipe ? -1 : undefined" class="craft-card">
          <div class="craft-card__header">
            <div class="min-w-0">
              <p class="field-kicker">{{ craftCategories[recipe.category] }}</p><h2 class="mt-2 text-xl font-bold">{{ recipe.title }}</h2><p class="mt-1 text-xs font-mono break-all text-muted-foreground">{{ recipe.id }}</p>
            </div>
            <button type="button" class="workspace-icon craft-favorite" :aria-pressed="favorites.includes(recipe.id)" :aria-label="(favorites.includes(recipe.id) ? 'Убрать из избранного: ' : 'Добавить в избранное: ') + recipe.title" @click="toggleFavorite(recipe.id)"><Star :class="['h-5 w-5 text-primary', favorites.includes(recipe.id) ? 'fill-current' : '']" aria-hidden="true" /></button>
          </div>
          <div class="craft-ingredients">
            <h3 class="craft-subhead"><Package class="h-4 w-4" aria-hidden="true" /> Ингредиенты</h3>
            <ol>
              <li v-for="(ingredient, i) in recipe.ingredients" :key="i"><strong>{{ i + 1 }}. {{ ingredient.label }}</strong><div class="craft-chips"><template v-for="name in ingredient.classes" :key="name"><a v-if="ingredientCeHref(name, ingredientRegion)" :href="ingredientCeHref(name, ingredientRegion) || undefined" target="_blank" rel="noopener noreferrer" class="craft-ingredient-link" :aria-label="'Конфигурация CE: ' + name + ' (в новой вкладке)'"><code>{{ name }}</code><ExternalLink class="h-4 w-4 shrink-0" aria-hidden="true" /></a><NuxtLink v-else-if="craftIngredientRecipeHref(recipes, recipe.id, name)" :to="craftIngredientRecipeHref(recipes, recipe.id, name) || undefined" no-prefetch class="craft-recipe-link" :aria-label="'Как изготовить: ' + name"><code>{{ name }}</code><span>Как изготовить</span></NuxtLink><code v-else>{{ name }}</code></template></div></li>
            </ol>
          </div>
          <div class="craft-results">
            <h3 class="craft-subhead"><ArrowRightLeft class="h-4 w-4" aria-hidden="true" /> Результат</h3>
            <ul v-if="recipe.results.length" class="space-y-2"><li v-for="result in recipe.results" :key="result.className"><strong>{{ result.label }}</strong><div class="craft-chips"><code>{{ result.className }}</code></div></li></ul>
            <p v-else class="text-sm text-muted-foreground">Новый предмет не подтверждён: рецепт может изменять исходный предмет. Смотрите условия ниже.</p>
          </div>
          <div class="craft-notes">
            <h3 class="craft-subhead"><Info class="h-4 w-4" aria-hidden="true" /> Условия в игре</h3>
            <ul v-if="recipe.notes.length" class="list-disc space-y-1 pl-4 text-sm leading-relaxed text-muted-foreground"><li v-for="note in recipe.notes" :key="note">{{ note }}</li></ul><p v-else class="text-sm text-muted-foreground">Дополнительные условия в этой выборке не указаны.</p>
          </div>
          <div class="craft-card__footer"><a :href="recipe.sourceUrl" target="_blank" rel="noopener noreferrer" class="craft-source-link"><ExternalLink class="h-4 w-4" aria-hidden="true" /> Проверить скрипт</a></div>
        </article>
      </div>
      <aside class="mt-8 border-t border-border pt-5 text-sm text-muted-foreground" aria-label="Источники и ограничения">
        <p><strong class="text-foreground">Только игровой справочник.</strong> Рецепты предназначены для механик DayZ, а раздел игровой медицины не является медицинским советом. Наличие ингредиентов, точные серверные условия и результат в конкретной сессии не проверяются.</p>
        <p class="mt-2">{{ catalog.attribution }} · <a :href="catalog.licenseUrl" target="_blank" rel="noopener noreferrer" class="underline underline-offset-4">{{ catalog.license }}</a> · скрипты {{ catalog.scriptRevision }}.</p>
        <p class="mt-1 break-all">Ревизия источника: <a :href="catalog.sourceUrl" target="_blank" rel="noopener noreferrer" class="underline underline-offset-4">{{ catalog.sourceRevision }}</a> · {{ catalog.sourceDate }}</p>
        <p v-if="catalog.registrationUrl" class="mt-1"><a :href="catalog.registrationUrl" target="_blank" rel="noopener noreferrer" class="underline underline-offset-4">Регистрация активных рецептов в игре</a></p>
      </aside>
    </template>
  </PageContainer>
</template>

<script setup lang="ts">
import { ArrowRightLeft, ExternalLink, FileCode2, Info, Package, Search, Star } from 'lucide-vue-next'
import sourceData from '~/data/craft-recipes.json'
import { dayzTerrains } from '~/utils/dayz-version'
import { ingredientCeHref } from '~/utils/craft-ingredient-links'
import { craftCategories, normalizeCraftFavorites, parseCraftCatalog, searchCraftRecipes, findExactCraftRecipe, craftIngredientRecipeHref, type CraftCategory, type CraftCatalog } from '~/utils/craft-catalog'
useSeoMeta({ title:'Рецепты и ремонт DayZ', description:'Проверенный игровой справочник бытовых рецептов и ремонта DayZ: ингредиенты, результаты и условия из официальных скриптов.' })
let catalog: CraftCatalog | null = null
try { catalog = parseCraftCatalog(sourceData) } catch { /* fail closed; never surface unverified rows */ }
const recipes = catalog?.recipes ?? []
const query = ref('')
const ingredientRegion = ref('')
const category = ref<CraftCategory | ''>('')
const favoritesOnly = ref(false)
const favorites = ref<string[]>([])
const ready = ref(false)
const storageAvailable = ref(true)
const storageKey = 'dayz-craft-favorites-v1'
const categoryCounts = Object.fromEntries(Object.keys(craftCategories).map(key=>[key,recipes.filter(recipe=>recipe.category===key).length])) as Record<CraftCategory,number>
const availableCategories = (Object.entries(craftCategories) as Array<[CraftCategory,string]>).filter(entry=>categoryCounts[entry[0]]>0)
const filtered = computed(()=>searchCraftRecipes(recipes, query.value, category.value || undefined, favoritesOnly.value, favorites.value))
const route = useRoute()
const recipeParameter = computed(() => route.query.recipe)
const directRecipe = computed(() => findExactCraftRecipe(recipes, recipeParameter.value))
const displayed = computed(() => directRecipe.value ? [directRecipe.value] : filtered.value)
watch([directRecipe, ready], async ([recipe, mounted]) => {
  if (!mounted || !recipe) return
  await nextTick()
  if (directRecipe.value?.id === recipe.id) document.getElementById('recipe-' + recipe.id)?.focus()
}, { flush: 'post' })

onMounted(()=>{
  try { favorites.value = normalizeCraftFavorites(JSON.parse(localStorage.getItem(storageKey) ?? '[]'), recipes) } catch { storageAvailable.value = false }
  ready.value = true
})
function toggleFavorite(id: string) {
  if (!recipes.some(recipe=>recipe.id===id)) return
  favorites.value = favorites.value.includes(id) ? favorites.value.filter(value=>value!==id) : [...favorites.value,id]
  try { localStorage.setItem(storageKey,JSON.stringify(favorites.value)) } catch { storageAvailable.value = false }
}
function resetFilters() { query.value='';category.value='';favoritesOnly.value=false }
</script>

<style scoped>
.craft-source { display:flex;align-items:flex-start;justify-content:space-between;gap:1rem;flex-wrap:wrap;padding:1rem;background:hsl(var(--card));border:1px solid hsl(var(--border)); }
.craft-source-link { display:inline-flex;align-items:center;gap:.45rem;color:hsl(var(--primary));text-decoration:underline;text-underline-offset:.2em;min-height:44px;font-size:.875rem;flex-shrink:0; }
.craft-toolbar { display:flex;flex-wrap:wrap;align-items:flex-end;gap:.8rem;margin-top:1rem;padding:1rem;background:hsl(var(--card));border:1px solid hsl(var(--border)); }
.craft-label { display:flex;flex:1 1 200px;min-width:0;flex-direction:column;gap:.4rem;font-size:.875rem;font-weight:600; }
.craft-search-field { display:flex;align-items:center;gap:.55rem;padding:0 .65rem;background:hsl(var(--background));border:1px solid hsl(var(--input)); }
.craft-search-field:focus-within { outline:2px solid hsl(var(--ring));outline-offset:2px; }
.craft-search-field input { width:100%;min-width:0;height:44px;background:transparent;font-size:16px;outline:none!important;box-shadow:none!important; }
.craft-select { height:46px;background:hsl(var(--background));border:1px solid hsl(var(--input));padding:0 .65rem; }
.craft-toggle,.craft-reset { display:inline-flex;align-items:center;justify-content:center;gap:.5rem;min-height:46px;padding:.5rem .75rem;border:1px solid hsl(var(--border));font-size:.875rem;font-weight:600; }
.craft-toggle:hover,.craft-reset:hover { background:hsl(var(--muted)); }
.craft-toggle[aria-pressed="true"],.craft-favorite[aria-pressed="true"] { border-color:hsl(var(--primary));background:hsl(var(--primary)/.12);color:hsl(var(--primary)); }
.craft-count { border-radius:999px;background:hsl(var(--muted));padding:.1rem .45rem;font-size:.75rem; }
.craft-card { display:flex;flex-direction:column;min-width:0;background:hsl(var(--card));border:1px solid hsl(var(--border)); }
.craft-card__header { display:flex;align-items:flex-start;justify-content:space-between;gap:.8rem;padding:1rem; }
.craft-ingredients,.craft-results,.craft-notes { border-top:1px solid hsl(var(--border));padding:.9rem 1rem; }
.craft-ingredients ol { display:grid;gap:.85rem;font-size:.875rem; }
.craft-results { background:hsl(var(--primary)/.05);font-size:.875rem; }
.craft-subhead { display:flex;align-items:center;gap:.45rem;font-size:.8rem;font-weight:700;color:hsl(var(--primary));margin-bottom:.55rem; }
.craft-chips { display:flex;flex-wrap:wrap;gap:.3rem;margin-top:.35rem; }
.craft-chips code { border:1px solid hsl(var(--border));background:hsl(var(--background));padding:.18rem .35rem;font-size:.75rem;overflow-wrap:anywhere;max-width:100%; }
.craft-lookup-toolbar {padding:.65rem .8rem;gap:.45rem;}
.craft-lookup-note { flex:2 1 270px;line-height:1.4; }
.craft-ingredient-link,.craft-recipe-link { display:inline-flex;align-items:center;gap:.3rem;min-height:44px;max-width:100%;padding:.28rem .4rem;border:1px solid hsl(var(--primary)/.55);color:hsl(var(--primary));text-decoration:underline;text-underline-offset:.2em; }
.craft-ingredient-link code,.craft-recipe-link code { min-width:0;border:0;background:transparent;padding:0; }
.craft-recipe-link { flex-wrap:wrap;column-gap:.6rem;font-size:.8rem; }
.craft-recipe-link:focus-visible { outline:2px solid hsl(var(--ring));outline-offset:2px; }
.craft-card__footer { margin-top:auto;border-top:1px solid hsl(var(--border));padding:.3rem 1rem; }
@media(max-width:640px) { .craft-toggle { flex:1; } .craft-reset { flex:0 0 auto; } }
</style>
