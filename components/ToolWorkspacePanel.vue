<template>
  <section class="workspace-panel" aria-labelledby="workspace-title">
    <div class="flex flex-wrap justify-between items-end gap-3">
      <div><p class="field-kicker">ЛИЧНЫЙ ТЕРМИНАЛ</p><h2 id="workspace-title" class="mt-1 text-2xl font-bold">Быстрый доступ</h2><p class="mt-2 text-sm text-muted-foreground">Избранное и история открытых разделов хранятся только в этом браузере.</p></div>
      <button type="button" class="workspace-search" @click="openSearch"><Search class="h-5 w-5 shrink-0" aria-hidden="true"/><span>Найти инструмент</span><kbd class="hidden sm:inline">Ctrl K</kbd></button>
    </div>
    <div v-if="initialized" class="workspace-grid">
      <div>
        <h3 class="workspace-subtitle"><Star class="h-4 w-4 text-primary" aria-hidden="true" /> Избранное</h3>
        <p v-if="!favoriteTools.length" class="workspace-empty">Нажмите звезду рядом с инструментом в списке ниже — он появится здесь.</p>
        <div v-for="tool in favoriteTools" :key="tool.path" class="workspace-link">
          <NuxtLink :to="tool.path"><ToolIcon :name="tool.icon" class="h-4 w-4 text-primary" /> {{ tool.title }}<ArrowRight class="ml-auto h-4 w-4" aria-hidden="true" /></NuxtLink>
          <button class="workspace-icon" type="button" :aria-label="'Убрать из избранного: ' + tool.title" @click="toggleFavorite(tool.path)"><Star class="h-5 w-5 text-primary fill-current" aria-hidden="true" /></button>
        </div>
      </div>
      <div>
        <div class="flex items-center justify-between gap-2"><h3 class="workspace-subtitle"><History class="h-4 w-4 text-primary" aria-hidden="true" /> Недавние</h3><button v-if="recentTools.length" type="button" class="workspace-clear" @click="clearRecent">Очистить</button></div>
        <p v-if="!recentTools.length" class="workspace-empty">Здесь появятся последние открытые инструменты.</p>
        <div v-for="tool in recentTools" :key="tool.path" class="workspace-link"><NuxtLink :to="tool.path"><ToolIcon :name="tool.icon" class="h-4 w-4 text-primary" /> {{ tool.title }}<ArrowRight class="ml-auto h-4 w-4" aria-hidden="true" /></NuxtLink></div>
      </div>
    </div>
    <div v-if="online !== null" class="workspace-status" role="status">
      <component :is="online ? Wifi : WifiOff" class="h-4 w-4 shrink-0" aria-hidden="true" />
      <span>{{ online ? 'Браузер сообщает о подключении' : 'Нет подключения к сети' }} · {{ shellControlled ? 'Автономная оболочка активна' : 'Автономная оболочка ещё не активна' }}. Данные и слои карты могут требовать сети.</span>
    </div>
    <p v-if="!storageAvailable" class="text-sm text-amber-500" role="status">Браузер ограничил локальное хранилище; изменения могут не сохраниться после закрытия.</p>
  </section>
</template>
<script setup lang="ts">
import { ArrowRight, History, Search, Star, Wifi, WifiOff } from 'lucide-vue-next'
import { toolForPath } from '~/utils/tool-catalog'
const { favorites, recent, initialized, storageAvailable, online, shellControlled, toggleFavorite, clearRecent, openSearch } = useToolWorkspace()
const favoriteTools = computed(() => favorites.value.flatMap(path => {const tool = toolForPath(path); return tool ? [tool] : []}))
const recentTools = computed(() => recent.value.flatMap(path => {const tool = toolForPath(path); return tool ? [tool] : []}))
</script>
