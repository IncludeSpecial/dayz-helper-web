<template>
  <section class="field-map" aria-labelledby="field-map-title">
    <div class="field-heading">
      <div>
        <p class="eyebrow">DayZ Helper / Field Kit</p>
        <h2 id="field-map-title">Личная карта</h2>
      </div>
      <span class="status-chip">Карта DayZ</span>
    </div>
    <p class="field-alert">Выберите регион. Карта откроется автоматически, а личные метки останутся в вашем браузере.</p>

    <div class="field-controls">
      <label>Регион
        <select v-model="terrainId">
          <option v-for="terrain in dayzTerrains" :key="terrain.id" :value="terrain.id">{{ terrain.label }}</option>
        </select>
      </label>
      <button type="button" class="field-secondary" @click="fitMap">Вся область</button>
      <button v-if="canFullscreen" type="button" class="field-secondary" @click="toggleFullscreen">
        {{ fullscreen ? 'Выйти из полноэкранного режима' : 'На весь экран' }}
      </button>
    </div>
    <p v-if="notice" role="status" class="field-notice">{{ notice }}</p>

    <div class="map-grid">
      <div ref="mapFrame" class="map-frame">
        <div class="map-stage">
          <button v-if="fullscreen" type="button" class="close-fullscreen" @click="toggleFullscreen">Выйти</button>
          <div ref="mapElement" class="native-map" :aria-label="'Карта: ' + terrain.label" tabindex="0"></div>
          <div v-if="overlayStatus !== 'ready'" class="map-message">
            <p v-if="overlayStatus === 'loading'" role="status">Загружаем карту: {{ terrain.label }}…</p>
            <template v-else>
              <p role="status">Карта не загрузилась.</p>
              <button type="button" class="field-secondary" @click="drawBasemap">Повторить</button>
              <a :href="terrain.url" target="_blank" rel="noopener noreferrer">Открыть карту XAM</a>
            </template>
          </div>
        </div>
        <div class="map-caption">
          X → восток · Z → север · Нажмите на карту для выбора координат
          <a href="/maps/NOTICE.txt">Карты © Bohemia Interactive · ADPL-SA</a>
        </div>
      </div>
      <aside class="marker-panel">
        <form @submit.prevent="addMarker" class="marker-form">
          <h3>Новая метка</h3>
          <label>Название
            <input ref="markerNameInput" v-model.trim="markerLabel" maxlength="80" placeholder="Например, лагерь" required />
          </label>
          <div class="coords">
            <label>X
              <input v-model.number="markerX" type="number" min="0" :max="terrain.size" required />
            </label>
            <label>Z
              <input v-model.number="markerZ" type="number" min="0" :max="terrain.size" required />
            </label>
          </div>
          <button type="submit" class="field-primary">Добавить метку</button>
        </form>

        <details v-if="legacyMarkers.length" class="legacy-markers">
          <summary>Метки с прежней сетки</summary>
          <p class="field-note">Старая сетка не совпадала с координатами игры. Выберите метку, уточните точку на карте и сохраните её заново.</p>
          <ul>
            <li v-for="mark in legacyMarkers" :key="mark.id">
              <button type="button" class="marker-focus" @click="reviewLegacyMarker(mark)">
                <strong>{{ mark.label }}</strong>
                <span>Раньше: X {{ mark.x }} · Y {{ mark.y }}</span>
              </button>
            </li>
          </ul>
        </details>

        <div class="marker-list">
          <label>Найти метку
            <input v-model="search" type="search" placeholder="По названию" />
          </label>
          <p class="field-note">{{ filteredMarkers.length }} из {{ personal.markers.length }} меток</p>
          <ul v-if="filteredMarkers.length">
            <li v-for="mark in filteredMarkers" :key="mark.id">
              <button type="button" class="marker-focus" @click="focusMarker(mark)">
                <strong>{{ mark.label }}</strong>
                <span>X {{ mark.x }} · Z {{ mark.y }}</span>
              </button>
              <button type="button" class="field-secondary" :aria-label="'Удалить ' + mark.label" @click="deleteMarker(mark.id)">×</button>
            </li>
          </ul>
          <p v-else class="field-note">Метки не найдены.</p>
        </div>

        <div class="distance-box">
          <h3>Прямая дистанция</h3>
          <label>От
            <select v-model="fromId" aria-label="От">
              <option value="">Выберите метку</option>
              <option v-for="mark in personal.markers" :key="mark.id" :value="mark.id">{{ mark.label }}</option>
            </select>
          </label>
          <label>До
            <select v-model="toId" aria-label="До">
              <option value="">Выберите метку</option>
              <option v-for="mark in personal.markers" :key="mark.id" :value="mark.id">{{ mark.label }}</option>
            </select>
          </label>
          <output class="distance" aria-live="polite">{{ distance === null ? '—' : distance.toLocaleString('ru-RU', { maximumFractionDigits: 1 }) + ' м' }}</output>
        </div>
      </aside>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, onBeforeUnmount, ref, watch } from 'vue'
import * as L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { dayzTerrains } from '~/utils/dayz-version'
import { blankMap, markerDistance, parsePersonalMap, type PersonalMarker } from '~/utils/native-map'

const terrainId = ref<(typeof dayzTerrains)[number]['id']>('chernarus')
const terrain = computed(() => dayzTerrains.find(item => item.id === terrainId.value) ?? dayzTerrains[0])
const personal = ref(blankMap())
const mapFrame = ref<HTMLDivElement | null>(null)
const canFullscreen = ref(false)
const fullscreen = ref(false)
const mapElement = ref<HTMLDivElement | null>(null)
const markerLabel = ref('')
const markerNameInput = ref<HTMLInputElement | null>(null)
const legacyMarkers = ref<PersonalMarker[]>([])
const markerX = ref(0)
const markerZ = ref(0)
const search = ref('')
const fromId = ref('')
const toId = ref('')
const notice = ref('')
const overlayStatus = ref<'loading' | 'ready' | 'error'>('loading')
let map: L.Map | undefined
let markerLayer: L.LayerGroup | undefined
let imageLayer: L.ImageOverlay | undefined
let observer: ResizeObserver | undefined

const filteredMarkers = computed(() => {
  const q = search.value.trim().toLocaleLowerCase('ru-RU')
  return personal.value.markers.filter(mark => mark.label.toLocaleLowerCase('ru-RU').includes(q))
})
const fromMarker = computed(() => personal.value.markers.find(mark => mark.id === fromId.value))
const toMarker = computed(() => personal.value.markers.find(mark => mark.id === toId.value))
const distance = computed(() => fromMarker.value && toMarker.value ? markerDistance(fromMarker.value, toMarker.value) : null)
const bounds = () => L.latLngBounds([0, 0], [terrain.value.size, terrain.value.size])
const storageKey = () => 'dayz-native-map-v2:' + terrainId.value
const inside = (x: number, y: number) => Number.isFinite(x) && Number.isFinite(y) && x >= 0 && y >= 0 && x <= terrain.value.size && y <= terrain.value.size

function save() {
  try {
    localStorage.setItem(storageKey(), JSON.stringify(personal.value))
  } catch {
    notice.value = 'Не удалось сохранить данные в браузере. Текущие метки пока доступны в этой вкладке.'
  }
}

function load() {
  try {
    personal.value = parsePersonalMap(localStorage.getItem(storageKey()))
    legacyMarkers.value = parsePersonalMap(localStorage.getItem('dayz-native-map-v1:' + terrainId.value)).markers
  } catch {
    personal.value = blankMap()
    legacyMarkers.value = []
    notice.value = 'Локальное хранилище недоступно.'
  }
  markerLabel.value = ''
  markerX.value = 0
  markerZ.value = 0
  fromId.value = ''
  toId.value = ''
  search.value = ''
}

function fitMap() {
  map?.fitBounds(bounds(), { padding: [14, 14] })
}

async function toggleFullscreen() {
  try {
    if (fullscreen.value) await document.exitFullscreen()
    else await mapFrame.value?.requestFullscreen()
  } catch {
    notice.value = 'Не удалось переключить полноэкранный режим.'
  }
}

function onFullscreenChange() {
  fullscreen.value = document.fullscreenElement === mapFrame.value
}

function drawBasemap() {
  if (!map) return
  imageLayer?.off()
  imageLayer?.remove()
  overlayStatus.value = 'loading'
  const layer = L.imageOverlay(terrain.value.basemap, bounds(), { alt: 'Карта: ' + terrain.value.label })
  imageLayer = layer
  layer
    .on('load', () => { if (imageLayer === layer) overlayStatus.value = 'ready' })
    .on('error', () => { if (imageLayer === layer) overlayStatus.value = 'error' })
    .addTo(map)
  map.setMaxBounds(bounds().pad(0.35))
  fitMap()
}

function drawMarkers() {
  markerLayer?.clearLayers()
  if (!markerLayer) return
  for (const mark of filteredMarkers.value) {
    if (!inside(mark.x, mark.y)) continue
    const safeText = document.createElement('span')
    safeText.textContent = mark.label
    L.circleMarker([mark.y, mark.x], { radius: 8, color: '#182419', fillColor: '#f5cb6b', fillOpacity: 1, weight: 2 })
      .bindTooltip(safeText, { direction: 'top', offset: [0, -4] })
      .on('click', () => { markerX.value = mark.x; markerZ.value = mark.y })
      .addTo(markerLayer)
  }
  if (fromMarker.value && toMarker.value && inside(fromMarker.value.x, fromMarker.value.y) && inside(toMarker.value.x, toMarker.value.y)) {
    L.polyline([[fromMarker.value.y, fromMarker.value.x], [toMarker.value.y, toMarker.value.x]], { color: '#f5cb6b', dashArray: '5 8', interactive: false }).addTo(markerLayer)
  }
}

function reviewLegacyMarker(mark: PersonalMarker) {
  markerLabel.value = mark.label
  markerX.value = 0
  markerZ.value = 0
  markerNameInput.value?.focus()
}

function addMarker() {
  if (!markerLabel.value || !inside(markerX.value, markerZ.value)) {
    notice.value = 'Введите название и координаты внутри области.'
    return
  }
  if (personal.value.markers.length >= 1000) {
    notice.value = 'Достигнут предел в 1000 меток для региона.'
    return
  }
  personal.value.markers.push({ id: crypto.randomUUID(), label: markerLabel.value.slice(0, 80), x: markerX.value, y: markerZ.value })
  markerLabel.value = ''
  notice.value = 'Метка добавлена.'
  save()
  drawMarkers()
}
function deleteMarker(id: string) {
  personal.value.markers = personal.value.markers.filter(mark => mark.id !== id)
  if (fromId.value === id) fromId.value = ''
  if (toId.value === id) toId.value = ''
  notice.value = 'Метка удалена.'
  save()
  drawMarkers()
}
function focusMarker(mark: PersonalMarker) {
  if (!inside(mark.x, mark.y)) {
    notice.value = 'Метка находится вне области.'
    return
  }
  if (map) map.setView([mark.y, mark.x], Math.max(map.getZoom(), map.getBoundsZoom(bounds()) + 2))
}

watch(terrainId, () => {
  notice.value = ''
  load()
  drawBasemap()
  drawMarkers()
})
watch([filteredMarkers, fromId, toId], drawMarkers)

onMounted(() => {
  load()
  document.addEventListener('fullscreenchange', onFullscreenChange)
})

watch(mapElement, element => {
  // Nuxt's client component may render its real template after onMounted.
  if (!element || map) return
  canFullscreen.value = Boolean(document.fullscreenEnabled && mapFrame.value?.requestFullscreen)
  map = L.map(element, {
    crs: L.CRS.Simple,
    minZoom: -12,
    maxZoom: 0,
    zoomSnap: 0.25,
    zoomDelta: 0.5,
    attributionControl: false,
  })
  markerLayer = L.layerGroup().addTo(map)
  L.control.scale({ imperial: false, maxWidth: 140 }).addTo(map)
  map.on('click', event => {
    const x = Math.round(event.latlng.lng)
    const y = Math.round(event.latlng.lat)
    if (overlayStatus.value === 'ready' && inside(x, y)) {
      markerX.value = x
      markerZ.value = y
    }
  })
  drawBasemap()
  drawMarkers()
  if (typeof ResizeObserver !== 'undefined') {
    observer = new ResizeObserver(() => map?.invalidateSize())
    observer.observe(element)
  }
}, { flush: 'post' })
onBeforeUnmount(() => {
  document.removeEventListener('fullscreenchange', onFullscreenChange)
  observer?.disconnect()
  imageLayer?.off()
  map?.remove()
  map = undefined
  imageLayer = undefined
  markerLayer = undefined
})
</script>

<style scoped>
.field-map { background: #171d17; border: 1px solid #49533f; border-radius: 1rem; padding: 1rem; color: #e8eadf; }
.field-heading { display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: .75rem; }
.eyebrow { color: #bdc39d; font-size: .75rem; letter-spacing: .12em; text-transform: uppercase; }
.field-heading h2 { font-size: 1.65rem; font-weight: 700; }
.status-chip { border: 1px solid #818b68; color: #d3ddad; border-radius: 999px; padding: .35rem .7rem; font-size: .8rem; }
.field-alert { margin: 1rem 0; border-left: 3px solid #f5cb6b; background: #262a20; padding: .75rem; line-height: 1.55; }
.field-controls { display: grid; grid-template-columns: repeat(auto-fit, minmax(9rem, 1fr)); gap: .75rem; align-items: end; }
.field-map label { display: grid; gap: .3rem; font-size: .85rem; color: #d1d6c6; }
.field-map input, .field-map select, .field-map button { min-height: 44px; border: 1px solid #626c51; border-radius: .45rem; color: #f0f3e7; background: #272e23; padding: .45rem .65rem; font-size: .9rem; }
.field-map input, .field-map select { width: 100%; min-width: 0; }
.field-map button { cursor: pointer; }
.field-map button:hover { border-color: #f5cb6b; }
.field-map :is(input, select, button):focus-visible { outline: 2px solid #f5cb6b; outline-offset: 3px; }
.field-map .field-primary { background: #c3cc91; color: #171d17; font-weight: 700; }
.map-frame:fullscreen { display: flex; flex-direction: column; border: 0; border-radius: 0; }
.map-frame:fullscreen .map-stage { flex: 1; min-height: 0; }
.map-frame:fullscreen .native-map { height: 100%; min-height: 0; }
.close-fullscreen { position: absolute; z-index: 2; top: .65rem; right: .65rem; }
.map-stage { position: relative; }
.map-message { position: absolute; inset: 0; z-index: 1; background: #262f22; display: flex; flex-flow: column wrap; align-content: center; align-items: center; justify-content: center; gap: .65rem; text-align: center; padding: 1rem; }
.map-message a, .map-caption a { color: #f5cb6b; text-decoration: underline; text-underline-offset: .15em; }
.map-caption a { display: block; margin-top: .28rem; width: fit-content; }
.field-note { color: #b8c0ab; font-size: .8rem; line-height: 1.4; margin: .55rem 0; }
.field-notice { margin: .7rem 0; color: #f5cb6b; }
.map-grid { margin-top: 1rem; display: grid; gap: .85rem; grid-template-columns: minmax(0,1fr); }
.map-frame { border: 1px solid #49533f; border-radius: .6rem; overflow: hidden; min-width: 0; }
.native-map { background: #262f22; min-height: 330px; height: min(60vh, 620px); z-index: 0; }
.native-map:focus-visible { outline: 2px solid #f5cb6b; outline-offset: -2px; }
.map-caption { color: #ced7bb; background: #20271d; padding: .55rem .65rem; font-size: .75rem; }
.marker-panel { background: #20271d; border: 1px solid #49533f; border-radius: .6rem; display: grid; gap: 1rem; padding: .8rem; align-content: start; min-width: 0; }
.marker-form, .distance-box { display: grid; gap: .55rem; }
.marker-panel h3 { font-weight: 650; color: #e8eadf; }
.coords { display: grid; grid-template-columns: repeat(2, minmax(0,1fr)); gap: .5rem; }
.marker-list, .distance-box { border-top: 1px solid #49533f; padding-top: .8rem; }
.legacy-markers summary { cursor: pointer; color: #f5cb6b; }
.legacy-markers li button { width: 100%; }
.marker-list ul, .legacy-markers ul { display: grid; gap: .35rem; max-height: 14rem; overflow: auto; margin: .5rem 0; padding: .1rem; }
.marker-list li { display: grid; grid-template-columns: minmax(0,1fr) 44px; gap: .35rem; }
.marker-focus { text-align: left; min-width: 0; display: grid; gap: .25rem; overflow-wrap: anywhere; }
.marker-focus span { font-size: .75rem; color: #b8c0ab; }
.distance { color: #f5cb6b; font-size: 1.3rem; font-weight: 700; }
.field-map :deep(.leaflet-container a) { color: #1b261a; }
@media (min-width: 880px) { .map-grid { grid-template-columns: minmax(0,1fr) minmax(220px,290px); } }
</style>
