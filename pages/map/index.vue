<template>
  <PageContainer>
    <PageHeader
      title="Интерактивная карта"
      description="Четыре региона DayZ 1.30, собственная координатная карта и личные метки."
      back-to="/"
      back-label="На главную"
    />

    <div class="mb-4 flex flex-wrap gap-2" role="group" aria-label="Режим карты">
      <Button :variant="mapMode === 'native' ? 'default' : 'outline'" class="min-h-11" :aria-pressed="mapMode === 'native'" @click="mapMode = 'native'">Своя карта · бета</Button>
      <Button :variant="mapMode === 'xam' ? 'default' : 'outline'" class="min-h-11" :aria-pressed="mapMode === 'xam'" @click="mapMode = 'xam'">Карта XAM</Button>
    </div>
    <NativeGameMap v-if="mapMode === 'native'" />

    <section v-else class="rounded-xl border border-border bg-card overflow-hidden dark:border-primary/20" aria-labelledby="map-title">
      <div id="map-title" class="sr-only">Карта DayZ</div>

      <!-- Панель действий -->
      <div class="flex flex-wrap items-center justify-between gap-3 px-4 py-3 border-b border-border bg-muted/20 dark:bg-muted/10">
        <div class="grid w-full gap-1.5 sm:w-auto">
          <label for="terrain" class="text-sm font-medium">Регион</label>
          <select
            id="terrain"
            v-model="terrainId"
            class="min-h-11 w-full rounded-md border border-border bg-background px-3 text-sm text-foreground focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring sm:min-w-56"
            @change="reloadMap"
          >
            <option v-for="terrain in dayzTerrains" :key="terrain.id" :value="terrain.id">
              {{ terrain.label }}
            </option>
          </select>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          <Button as-child size="sm" variant="outline">
            <a :href="selectedTerrain.url" target="_blank" rel="noopener noreferrer">В новой вкладке</a>
          </Button>
          <Button size="sm" variant="outline" type="button" @click="reloadMap">
            Обновить
          </Button>
          <Button size="sm" type="button" @click="toggleFullscreen">
            На весь экран
          </Button>
        </div>
      </div>

      <!-- Карта -->
      <div
        ref="mapContainer"
        class="relative h-[65vh] min-h-[320px] md:h-[75vh] bg-muted/30"
      >
        <iframe
          :key="iframeKey"
          :src="selectedTerrain.url"
          class="absolute inset-0 w-full h-full border-0"
          loading="lazy"
          :title="`Карта DayZ: ${selectedTerrain.label}`"
        />
      </div>
    </section>

    <p v-if="mapMode === 'xam'" class="mt-4 text-center text-xs text-muted-foreground">
      Карта открывается с внешнего сайта. Для полноэкранного режима нажмите кнопку выше.
    </p>
  </PageContainer>
</template>

<script setup lang="ts">
import { computed, ref, onMounted, onBeforeUnmount } from 'vue'
import { dayzTerrains } from '~/utils/dayz-version'
import { Button } from '~/components/ui/button'

useSeoMeta({
  title: 'Карта',
  description: 'Интерактивная карта DayZ в отдельном окне с удобным полноэкранным режимом.'
})

const mapMode = ref<'xam' | 'native'>('xam')
const terrainId = ref<(typeof dayzTerrains)[number]['id']>('chernarus')
const selectedTerrain = computed(() => dayzTerrains.find((terrain) => terrain.id === terrainId.value) ?? dayzTerrains[0])
const mapContainer = ref<HTMLElement | null>(null)
const iframeKey = ref(0)

function reloadMap () {
  iframeKey.value += 1
}

let isFullscreen = false
function toggleFullscreen () {
  const el = mapContainer.value
  if (!el) return
  if (!isFullscreen) {
    el.requestFullscreen?.()
    isFullscreen = true
  } else {
    document.exitFullscreen?.()
    isFullscreen = false
  }
}

function onFullscreenChange () {
  if (!document.fullscreenElement) {
    isFullscreen = false
  }
}

onMounted(() => {
  document.addEventListener('fullscreenchange', onFullscreenChange)
})
onBeforeUnmount(() => {
  document.removeEventListener('fullscreenchange', onFullscreenChange)
})
</script>
