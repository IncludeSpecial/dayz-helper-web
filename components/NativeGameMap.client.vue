<template>
  <section class="field-map" aria-labelledby="field-map-title">
    <div class="field-heading">
      <div>
        <p class="eyebrow">DayZ Helper / Field Kit</p>
        <h1 id="field-map-title">Интерактивная карта</h1>
      </div>
      <span class="status-chip">4 региона · DayZ</span>
    </div>
    <p class="field-alert">Выберите регион, слои и инструменты. Метки хранятся в вашем браузере.</p>

    <div class="field-controls">
      <label>Регион
        <select v-model="terrainId" aria-label="Регион">
          <option v-for="terrain in dayzTerrains" :key="terrain.id" :value="terrain.id">{{ terrain.label }}</option>
        </select>
      </label>
      <div class="map-mode" role="group" aria-label="Вид карты">
        <button type="button" :aria-pressed="mapMode === 'satellite'" @click="setMapMode('satellite')">Спутник</button>
        <button type="button" :aria-pressed="mapMode === 'schematic'" @click="setMapMode('schematic')">Схема объектов</button>
      </div>
      <button type="button" class="field-secondary" @click="fitMap">Вся область</button>
      <button v-if="canFullscreen" type="button" class="field-secondary" @click="toggleFullscreen">
        {{ fullscreen ? 'Выйти из полноэкранного режима' : 'На весь экран' }}
      </button>
    </div>
    <div class="resolution-note" role="status">
      <template v-if="mapMode === 'satellite'">
        {{ detailStatus === 'ready' ? 'Подложка максимального качества' : 'Обзорная подложка' }} {{ activePixels }} × {{ activePixels }} px · {{ metresPerPixel }} м/px. Масштаб ограничен её разрешением.
        <span v-if="detailStatus === 'loading'">Загружаем чёткую подложку…</span>
        <button v-if="detailStatus === 'error'" type="button" @click="loadDetail">Повторить улучшение</button>
        <button v-if="atSatelliteLimit && detailStatus !== 'loading'" type="button" @click="setMapMode('schematic')">Приблизить объекты</button>
      </template>
      <template v-else>
        Векторная схема CE: точки объектов и координатная сетка без растягивания спутника. Это не план зданий или дорог.
      </template>
    </div>
    <p v-if="notice" role="status" class="field-notice">{{ notice }}</p>

    <div class="map-grid" :class="{ 'panel-closed': !panelOpen }">
      <div ref="mapFrame" class="map-frame">
        <div class="map-tools">
          <button type="button" class="field-secondary" :aria-expanded="panelOpen" aria-controls="map-panel" @click="panelOpen = !panelOpen">{{ panelOpen ? 'Скрыть панель' : 'Слои и метки' }}</button>
          <div class="tool-group" role="group" aria-label="Инструменты карты">
            <button type="button" :aria-pressed="tool === 'select'" @click="changeTool('select')">Точка</button>
            <button type="button" :aria-pressed="tool === 'route'" @click="changeTool('route')">Маршрут</button>
            <button type="button" :aria-pressed="tool === 'circle'" @click="changeTool('circle')">Радиус</button>
          </div>
          <button v-if="tool !== 'select'" type="button" class="field-secondary" @click="undoMeasure" :disabled="!measurePoints.length">Назад</button>
          <button v-if="tool !== 'select'" type="button" class="field-secondary" @click="clearMeasure" :disabled="!measurePoints.length">Очистить</button>
        </div>
        <div v-if="tool !== 'select'" class="measure-toolbar" role="status">
          {{ tool === 'route' ? 'Нажимайте точки маршрута' : 'Нажмите центр, затем край круга' }}
          <strong>{{ tool === 'circle' ? 'Радиус: ' : 'Дистанция: ' }}{{ formatMetres(measureTotal) }}</strong>
        </div>
        <div class="map-stage">
          <button v-if="fullscreen" type="button" class="close-fullscreen" @click="toggleFullscreen">Выйти</button>
          <div ref="mapElement" class="native-map" :class="{ 'schematic-map': mapMode === 'schematic' }" :aria-label="(mapMode === 'schematic' ? 'Схема: ' : 'Карта: ') + terrain.label" tabindex="0"></div>
          <div v-if="mapMode === 'satellite' && overlayStatus !== 'ready'" class="map-message">
            <p v-if="overlayStatus === 'loading'" role="status">Загружаем карту: {{ terrain.label }}…</p>
            <template v-else>
              <p role="status">Карта не загрузилась.</p>
              <button type="button" class="field-secondary" @click="drawBasemap">Повторить</button>
              <button type="button" @click="setMapMode('schematic')">Открыть схему объектов</button>
              <a :href="terrain.url" target="_blank" rel="noopener noreferrer">Открыть карту XAM</a>
            </template>
          </div>
        </div>
        <div class="map-caption">
          <span>X {{ displayCoordinates.x }} · Z {{ displayCoordinates.z }} · X → восток, Z → север</span>
          <button type="button" class="copy-coords" @click="copyCoordinates">Копировать X/Z</button>
          <a href="/maps/NOTICE.txt">Карты © Bohemia Interactive · ADPL-SA</a>
        </div>
      </div>
      <aside v-show="panelOpen" id="map-panel" class="marker-panel">
        <div class="panel-tabs" role="group" aria-label="Раздел панели">
          <button type="button" :aria-pressed="panelTab === 'layers'" @click="panelTab = 'layers'">Слои</button>
          <button type="button" :aria-pressed="panelTab === 'markers'" @click="panelTab = 'markers'">Метки</button>
        </div>
        <form @submit.prevent="goToCoordinates" class="marker-form">
          <h3>Перейти по координатам</h3>
          <label>X / Z (м)
            <input v-model.trim="coordinateInput" placeholder="Например, 6400, 11250" />
          </label>
          <button type="submit" class="field-secondary">Перейти</button>
        </form>
        <section v-show="panelTab === 'layers'" class="layer-panel">
          <h3>Слои объектов</h3>
          <p v-if="dataStatus === 'loading'" class="field-note" role="status">Загружаем данные объектов…</p>
          <p v-else-if="dataStatus === 'error'" class="field-note" role="status">Объекты временно недоступны. Подложка и метки работают. <button type="button" @click="loadData">Повторить</button></p>
          <template v-else>
            <label>Поиск по объектам
              <input v-model.trim="objectQuery" type="search" placeholder="Название или тип объекта" />
            </label>
            <p v-if="objectQuery && objectQuery.length < 2" class="field-note">Введите не менее двух символов.</p>
            <ul v-if="objectQuery.length >= 2" class="object-results">
              <li v-for="(point, index) in objectResults" :key="index">
                <button type="button" class="marker-focus" @click="focusObject(point)">
                  <strong>{{ point.label }}</strong>
                  <span>{{ categoryById.get(point.category)?.label }} · X {{ Math.round(point.x) }} · Z {{ Math.round(point.z) }}</span>
                </button>
              </li>
              <li v-if="!objectResults.length" class="field-note">Ничего не найдено.</li>
            </ul>
            <label v-if="data.tierOverlay" class="category-row">
              <input v-model="tiersEnabled" type="checkbox" />
              Зоны лута (Tier)
            </label>
            <ul v-if="data.tierOverlay && tiersEnabled" class="tier-legend">
              <li v-for="tier in data.tierOverlay.legend" :key="tier.label"><span class="category-dot" :style="{ backgroundColor: tier.color }" aria-hidden="true"></span>{{ tier.label }}</li>
            </ul>
            <div class="layer-actions"><button type="button" @click="enableSparse">Основные</button><button type="button" @click="enabledCategories = []">Скрыть все</button></div>
            <ul class="category-list">
              <li v-for="category in data.categories" :key="category.id">
                <label class="category-row">
                  <input v-model="enabledCategories" type="checkbox" :value="category.id" />
                  <span class="category-dot" :style="{ backgroundColor: category.color }" aria-hidden="true"></span>
                  <span>{{ category.label }}</span><small>{{ category.count.toLocaleString('ru-RU') }}</small>
                </label>
              </li>
            </ul>
            <p class="field-note" role="status">{{ visibleCount.toLocaleString('ru-RU') }} объектов на экране. {{ hiddenDense ? 'Приблизьте карту для плотных слоёв. ' : '' }}{{ clipped ? 'Показано не более 1500 объектов; приблизьте карту. ' : '' }}Данные из официальных конфигураций Central Economy (CE), а не прямой эфир сервера: точки не гарантируют наличие предмета или события.</p>
          </template>
        </section>
        <div v-show="panelTab === 'markers'" class="personal-panel">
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
        </div>
      </aside>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, onBeforeUnmount, ref, shallowRef, watch } from 'vue'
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
const mapMode = ref<'satellite' | 'schematic'>('satellite')
const mapZoom = ref(-12)
const detailStatus = ref<'idle' | 'loading' | 'ready' | 'error'>('idle')
let detailLayer: L.ImageOverlay | undefined
const activePixels = computed(() => detailStatus.value === 'ready' ? terrain.value.basemapPixels : 2048)
const satelliteMaxZoom = computed(() => Math.floor(Math.log2(activePixels.value / terrain.value.size) * 4) / 4)
const metresPerPixel = computed(() => (terrain.value.size / activePixels.value).toLocaleString('ru-RU', { maximumFractionDigits: 2 }))
const atSatelliteLimit = computed(() => mapZoom.value >= satelliteMaxZoom.value - 0.001)
let gridLayer: L.LayerGroup | undefined
const overlayStatus = ref<'loading' | 'ready' | 'error'>('loading')
let map: L.Map | undefined
let markerLayer: L.LayerGroup | undefined
let imageLayer: L.ImageOverlay | undefined
let observer: ResizeObserver | undefined

const filteredMarkers = computed(() => {
  const q = search.value.trim().toLocaleLowerCase('ru-RU')
  return personal.value.markers.filter(mark => mark.label.toLocaleLowerCase('ru-RU').includes(q))
})
type MapPoint = { x: number; z: number; category: string; label: string; detail?: string; radius?: number }
type MapCategory = { id: string; label: string; color: string; count: number }
type MapData = { revision: string; points: MapPoint[]; categories: MapCategory[]; tierOverlay?: { url: string; legend: Array<{ label: string; color: string }> } }
const emptyData = (): MapData => ({ revision: '', points: [], categories: [] })
const data = shallowRef<MapData>(emptyData())
const dataStatus = ref<'loading' | 'ready' | 'error'>('loading')
const panelOpen = ref(true)
const panelTab = ref<'layers' | 'markers'>('layers')
const enabledCategories = ref<string[]>([])
const tiersEnabled = ref(false)
let tierLayer: L.ImageOverlay | undefined
const objectQuery = ref('')
const visibleCount = ref(0)
const hiddenDense = ref(false)
const clipped = ref(false)
const categoryById = computed(() => new Map(data.value.categories.map(category => [category.id, category])))
const objectResults = computed(() => {
  const q = objectQuery.value.trim().toLocaleLowerCase('ru-RU')
  if (q.length < 2) return []
  return data.value.points.filter(point => [point.label, point.detail, categoryById.value.get(point.category)?.label].some(text => text?.toLocaleLowerCase('ru-RU').includes(q))).slice(0, 35)
})
const coordinateInput = ref('')
const displayCoordinates = ref({ x: 0, z: 0 })
const tool = ref<'select' | 'route' | 'circle'>('select')
const measurePoints = ref<L.LatLng[]>([])
const measureTotal = computed(() => measurePoints.value.slice(1).reduce((sum, point, index) => sum + Math.hypot(point.lng - measurePoints.value[index].lng, point.lat - measurePoints.value[index].lat), 0))
let objectsLayer: L.LayerGroup | undefined
let selectionLayer: L.LayerGroup | undefined
let measureLayer: L.LayerGroup | undefined
let objectsRenderer: L.Canvas | undefined
let request: AbortController | undefined
let activeRequest = 0

const fromMarker = computed(() => personal.value.markers.find(mark => mark.id === fromId.value))
const toMarker = computed(() => personal.value.markers.find(mark => mark.id === toId.value))
const distance = computed(() => fromMarker.value && toMarker.value ? markerDistance(fromMarker.value, toMarker.value) : null)
const bounds = () => L.latLngBounds([0, 0], [terrain.value.size, terrain.value.size])
const storageKey = () => 'dayz-native-map-v2:' + terrainId.value
const inside = (x: number, y: number) => Number.isFinite(x) && Number.isFinite(y) && x >= 0 && y >= 0 && x <= terrain.value.size && y <= terrain.value.size

function formatMetres(value: number) {
  return value >= 1000 ? (value / 1000).toLocaleString('ru-RU', { maximumFractionDigits: 2 }) + ' км' : Math.round(value).toLocaleString('ru-RU') + ' м'
}

function enableSparse() {
  enabledCategories.value = data.value.categories.filter(category => ['water', 'medic', 'police', 'firefighter', 'contamination'].includes(category.id) && category.count > 0).map(category => category.id)
}

async function loadData() {
  request?.abort()
  request = new AbortController()
  const id = ++activeRequest
  dataStatus.value = 'loading'
  tiersEnabled.value = false
  drawTiers()
  data.value = emptyData()
  enabledCategories.value = []
  objectQuery.value = ''
  selectionLayer?.clearLayers()
  drawObjects()
  try {
    const response = await fetch('/maps/data/' + terrainId.value + '.json', { signal: request.signal })
    if (!response.ok) throw new Error('Data unavailable')
    const result = await response.json() as MapData
    if (!Array.isArray(result.points) || !Array.isArray(result.categories)) throw new Error('Invalid map data')
    if (id !== activeRequest) return
    data.value = result
    let saved: string[] | null = null
    try {
      const raw = localStorage.getItem('dayz-map-layers:' + terrainId.value)
      if (raw) {
        const list = JSON.parse(raw)
        if (Array.isArray(list)) saved = list.filter(item => typeof item === 'string' && categoryById.value.has(item))
      }
    } catch { /* Local preferences optional */ }
    if (saved) enabledCategories.value = saved
    else enableSparse()
    dataStatus.value = 'ready'
    drawObjects()
  } catch {
    if (id === activeRequest) dataStatus.value = 'error'
  }
}

function drawTiers() {
  tierLayer?.remove()
  tierLayer = undefined
  if (!map || !tiersEnabled.value || !data.value.tierOverlay) return
  const url = data.value.tierOverlay.url
  if (!/^\/maps\/data\/[a-z]+-tiers\.webp$/.test(url)) return
  const layer = L.imageOverlay(url, bounds(), { pane: 'tiersPane', opacity: .46, interactive: false })
  tierLayer = layer
  layer.on('error', () => {
    if (tierLayer !== layer) return
    notice.value = 'Не удалось загрузить зоны лута.'
    tiersEnabled.value = false
  }).addTo(map)
}
watch(tiersEnabled, drawTiers)

function popupText(point: MapPoint) {
  const wrapper = document.createElement('div')
  const heading = document.createElement('strong')
  heading.textContent = point.label
  wrapper.append(heading)
  const detail = document.createElement('div')
  detail.textContent = (point.detail ? point.detail + ' · ' : '') + 'X ' + Math.round(point.x) + ' · Z ' + Math.round(point.z)
  wrapper.append(detail)
  return wrapper
}

function drawObjects() {
  objectsLayer?.clearLayers()
  visibleCount.value = 0
  hiddenDense.value = false
  clipped.value = false
  if (!map || !objectsLayer || !objectsRenderer) return
  const view = map.getBounds().pad(0.08)
  const zoom = map.getZoom()
  const selected = new Set(enabledCategories.value)
  const labelCells = new Set<string>()
  for (const point of data.value.points) {
    if (!selected.has(point.category) || !inside(point.x, point.z)) continue
    const category = categoryById.value.get(point.category)
    if (!category) continue
    if (category.count > 800 && zoom < -3) { hiddenDense.value = true; continue }
    if (!view.contains([point.z, point.x])) continue
    if (visibleCount.value >= 1500) { clipped.value = true; break }
    const options = { renderer: objectsRenderer, pane: 'objectsPane', fillColor: category.color, weight: 1.25 }
    const feature = point.radius && point.radius > 0
      ? L.circle([point.z, point.x], { ...options, radius: point.radius, fillOpacity: 0.24, color: category.color })
      : L.circleMarker([point.z, point.x], { ...options, radius: 5, fillOpacity: 0.9, color: '#151b15' })
    feature.bindPopup(() => popupText(point)).addTo(objectsLayer)
    if (mapMode.value === 'schematic' && zoom >= -1 && labelCells.size < 60 && !point.radius) {
      const px = map.latLngToContainerPoint([point.z, point.x])
      const cell = Math.floor(px.x / 155) + ':' + Math.floor(px.y / 40)
      if (!labelCells.has(cell)) {
        labelCells.add(cell)
        const label = document.createElement('span')
        label.textContent = point.label
        feature.bindTooltip(label, { permanent: true, direction: 'right', offset: [4, 0], className: 'object-text-label', opacity: .94 })
      }
    }
    visibleCount.value++
  }
}

function drawSchematicGrid() {
  gridLayer?.clearLayers()
  if (mapMode.value !== 'schematic' || !map || !gridLayer) return
  const view = map.getBounds()
  const west = Math.max(0, view.getWest()), east = Math.min(terrain.value.size, view.getEast())
  const south = Math.max(0, view.getSouth()), north = Math.min(terrain.value.size, view.getNorth())
  const metres = 110 / Math.pow(2, map.getZoom())
  const candidates = [25, 50, 100, 250, 500, 1000, 2500, 5000]
  const step = candidates.find(value => value >= metres) ?? 10000
  const style = { pane: 'gridPane', color: '#667357', opacity: .46, weight: 1, interactive: false }
  for (let x = Math.ceil(west / step) * step; x <= east; x += step) L.polyline([[south, x], [north, x]], style).addTo(gridLayer)
  for (let z = Math.ceil(south / step) * step; z <= north; z += step) L.polyline([[z, west], [z, east]], style).addTo(gridLayer)
  L.rectangle(bounds(), { ...style, fill: false, opacity: .9 }).addTo(gridLayer)
}

function refreshMapView() {
  if (!map) return
  mapZoom.value = map.getZoom()
  if (mapMode.value === 'satellite' && overlayStatus.value === 'ready' && detailStatus.value === 'idle' && mapZoom.value >= Math.log2(1024 / terrain.value.size)) loadDetail()
  drawSchematicGrid()
  drawObjects()
}

function loadDetail() {
  if (!map || detailStatus.value === 'loading' || detailStatus.value === 'ready') return
  detailStatus.value = 'loading'
  const layer = L.imageOverlay('/maps/detail/' + terrainId.value + '.webp', bounds(), {
    pane: 'tilePane', opacity: 0, alt: 'Карта высокой чёткости: ' + terrain.value.label
  })
  detailLayer = layer
  layer.on('load', () => {
    if (detailLayer !== layer) return
    detailStatus.value = 'ready'
    imageLayer?.remove()
    imageLayer = layer
    detailLayer = undefined
    layer.setOpacity(mapMode.value === 'satellite' ? 1 : 0)
    if (mapMode.value === 'satellite') map?.setMaxZoom(satelliteMaxZoom.value)
    refreshMapView()
  }).on('error', () => {
    if (detailLayer !== layer) return
    detailLayer = undefined
    layer.remove()
    detailStatus.value = 'error'
  }).addTo(map)
}

function setMapMode(value: typeof mapMode.value) {
  if (mapMode.value === value) return
  mapMode.value = value
  if (!map) return
  if (value === 'satellite') {
    map.setView(map.getCenter(), Math.min(map.getZoom(), satelliteMaxZoom.value), { animate: false })
    map.setMaxZoom(satelliteMaxZoom.value)
    imageLayer?.setOpacity(1)
  } else {
    imageLayer?.setOpacity(0)
    map.setMaxZoom(2)
    map.setZoom(Math.max(-1, map.getZoom()), { animate: false })
  }
  refreshMapView()
}

function focusObject(point: MapPoint) {
  if (!map || !selectionLayer || !inside(point.x, point.z)) return
  if (!enabledCategories.value.includes(point.category)) enabledCategories.value = [...enabledCategories.value, point.category]
  selectionLayer.clearLayers()
  map.setView([point.z, point.x], Math.max(mapMode.value === 'schematic' ? 0 : satelliteMaxZoom.value, map.getZoom()), { animate: false })
  L.circleMarker([point.z, point.x], { radius: 9, color: '#f5cb6b', fillOpacity: 0, weight: 3 }).addTo(selectionLayer).bindPopup(popupText(point)).openPopup()
  setCoordinates(Math.round(point.x), Math.round(point.z))
  if (window.innerWidth < 880) panelOpen.value = false
}

function setCoordinates(x: number, z: number) {
  displayCoordinates.value = { x, z }
  markerX.value = x
  markerZ.value = z
}

function goToCoordinates() {
  const values = coordinateInput.value.split(/[\s,;]+/).filter(Boolean).map(Number)
  if (values.length !== 2 || !inside(values[0], values[1])) {
    notice.value = 'Введите две координаты X и Z в пределах текущей карты.'
    return
  }
  const [x, z] = values
  setCoordinates(x, z)
  map?.setView([z, x], mapMode.value === 'schematic' ? 0 : satelliteMaxZoom.value, { animate: false })
  selectionLayer?.clearLayers()
  if (selectionLayer) L.circleMarker([z, x], { radius: 9, color: '#f5cb6b', fillOpacity: 0, weight: 3 }).addTo(selectionLayer)
  notice.value = 'Координаты найдены.'
  if (window.innerWidth < 880) panelOpen.value = false
}

async function copyCoordinates() {
  try {
    await navigator.clipboard.writeText(displayCoordinates.value.x + ' ' + displayCoordinates.value.z)
    notice.value = 'Координаты скопированы.'
  } catch { notice.value = 'Копирование недоступно. Координаты указаны под картой.' }
}

function changeTool(value: typeof tool.value) {
  if (tool.value !== value) clearMeasure()
  tool.value = value
}
function clearMeasure() { measurePoints.value = []; drawMeasure() }
function undoMeasure() { measurePoints.value = measurePoints.value.slice(0, -1); drawMeasure() }
function drawMeasure() {
  measureLayer?.clearLayers()
  if (!measureLayer) return
  const points = measurePoints.value
  for (const point of points) L.circleMarker(point, { radius: 5, color: '#111', fillColor: '#f5cb6b', fillOpacity: 1, interactive: false }).addTo(measureLayer)
  if (points.length < 2) return
  L.polyline(points, { color: '#f5cb6b', weight: 3, dashArray: '6 5', interactive: false }).addTo(measureLayer)
  if (tool.value === 'circle') L.circle(points[0], { radius: measureTotal.value, color: '#f5cb6b', fillColor: '#f5cb6b', fillOpacity: 0.12, interactive: false }).addTo(measureLayer)
}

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
  coordinateInput.value = ''
  displayCoordinates.value = { x: 0, z: 0 }
  clearMeasure()
}

function fitMap() {
  map?.fitBounds(bounds(), { padding: [14, 14], animate: false })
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
  imageLayer?.remove()
  detailLayer?.remove()
  detailLayer = undefined
  detailStatus.value = 'idle'
  overlayStatus.value = 'loading'
  map.setMaxZoom(mapMode.value === 'satellite' ? satelliteMaxZoom.value : 2)
  const layer = L.imageOverlay(terrain.value.basemap, bounds(), { pane: 'tilePane', alt: 'Карта: ' + terrain.value.label, opacity: mapMode.value === 'satellite' ? 1 : 0 })
  imageLayer = layer
  layer
    .on('load', () => { if (imageLayer === layer) { overlayStatus.value = 'ready'; refreshMapView() } })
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
  loadData()
})
watch([filteredMarkers, fromId, toId], drawMarkers)
watch(enabledCategories, () => {
  if (dataStatus.value !== 'ready') return
  try { localStorage.setItem('dayz-map-layers:' + terrainId.value, JSON.stringify(enabledCategories.value)) } catch { /* optional preferences */ }
  drawObjects()
}, { deep: true })

onMounted(() => {
  load()
  panelOpen.value = window.innerWidth >= 880
  document.addEventListener('fullscreenchange', onFullscreenChange)
})

watch(mapElement, element => {
  // Nuxt's client component may render its real template after onMounted.
  if (!element || map) return
  canFullscreen.value = Boolean(document.fullscreenEnabled && mapFrame.value?.requestFullscreen)
  map = L.map(element, {
    crs: L.CRS.Simple,
    minZoom: -12,
    maxZoom: satelliteMaxZoom.value,
    zoomSnap: 0.25,
    zoomDelta: 0.5,
    attributionControl: false,
  })
  map.createPane('gridPane').style.zIndex = '310'
  map.createPane('tiersPane').style.zIndex = '350'
  map.createPane('objectsPane').style.zIndex = '390'
  objectsRenderer = L.canvas({ pane: 'objectsPane', padding: 0.1 })
  gridLayer = L.layerGroup().addTo(map)
  objectsLayer = L.layerGroup().addTo(map)
  selectionLayer = L.layerGroup().addTo(map)
  measureLayer = L.layerGroup().addTo(map)
  markerLayer = L.layerGroup().addTo(map)
  map.on('moveend zoomend', refreshMapView)
  L.control.scale({ imperial: false, maxWidth: 140 }).addTo(map)
  map.on('click', event => {
    const x = Math.round(event.latlng.lng)
    const y = Math.round(event.latlng.lat)
    if ((mapMode.value === 'schematic' || overlayStatus.value === 'ready') && inside(x, y)) {
      setCoordinates(x, y)
      if (tool.value !== 'select') {
        if (tool.value === 'circle' && measurePoints.value.length >= 2) measurePoints.value = []
        measurePoints.value = [...measurePoints.value, L.latLng(y, x)]
        drawMeasure()
      }
    }
  })
  drawBasemap()
  drawMarkers()
  loadData()
  if (typeof ResizeObserver !== 'undefined') {
    observer = new ResizeObserver(() => map?.invalidateSize())
    observer.observe(element)
  }
}, { flush: 'post' })
onBeforeUnmount(() => {
  activeRequest++
  request?.abort()
  document.removeEventListener('fullscreenchange', onFullscreenChange)
  observer?.disconnect()
  map?.remove()
  map = undefined
  imageLayer = undefined
  detailLayer = undefined
  markerLayer = undefined
  objectsLayer = undefined
  gridLayer = undefined
  measureLayer = undefined
  selectionLayer = undefined
  objectsRenderer = undefined
})
</script>

<style scoped>
.field-map { background: #171d17; border: 1px solid #49533f; border-radius: 1rem; padding: 1rem; color: #e8eadf; }
.field-heading { display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: .75rem; }
.eyebrow { color: #bdc39d; font-size: .75rem; letter-spacing: .12em; text-transform: uppercase; }
.field-heading h1 { font-size: 1.65rem; font-weight: 700; }
.status-chip { border: 1px solid #818b68; color: #d3ddad; border-radius: 999px; padding: .35rem .7rem; font-size: .8rem; }
.field-alert { margin: .35rem 0 .65rem; color: #b8c0ab; font-size: .85rem; line-height: 1.4; }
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
.map-stage { position: relative; overflow: hidden; }
.map-message { position: absolute; inset: 0; z-index: 1; background: #262f22; display: flex; flex-flow: column wrap; align-content: center; align-items: center; justify-content: center; gap: .65rem; text-align: center; padding: 1rem; }
.map-message a, .map-caption a { color: #f5cb6b; text-decoration: underline; text-underline-offset: .15em; }
.map-caption a { display: block; margin-top: .28rem; width: fit-content; }
.field-note { color: #b8c0ab; font-size: .8rem; line-height: 1.4; margin: .55rem 0; }
.field-notice { margin: .7rem 0; color: #f5cb6b; }
.map-grid { margin-top: 1rem; display: grid; gap: .85rem; grid-template-columns: minmax(0,1fr); }
.map-frame { border: 1px solid #49533f; border-radius: .6rem; overflow: hidden; min-width: 0; }
.native-map { background: #262f22; min-height: 330px; height: max(440px, calc(100dvh - 310px)); z-index: 0; }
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

.map-grid.panel-closed { grid-template-columns: minmax(0,1fr); }
.map-tools, .tool-group, .panel-tabs, .layer-actions { display: flex; flex-wrap: wrap; gap: .35rem; }
.map-tools { position: relative; z-index: 1; scroll-margin-top: 80px; padding: .5rem; border-bottom: 1px solid #49533f; }
.tool-group button, .panel-tabs button { flex: 1; }
.field-map button[aria-pressed="true"] { background: #c3cc91; color: #172019; border-color: #c3cc91; font-weight: 700; }
.field-map button:disabled { opacity: .5; cursor: not-allowed; }
.measure-toolbar { display: flex; justify-content: space-between; gap: .5rem; flex-wrap: wrap; padding: .5rem; color: #f5cb6b; font-size: .82rem; }

.map-mode { display: flex; gap: .35rem; flex-wrap: wrap; }
.map-mode button { flex: 1; }
.resolution-note { color: #b8c0ab; font-size: .82rem; padding: .5rem 0 0; display: flex; flex-wrap: wrap; align-items: center; gap: .42rem; }
.field-map .resolution-note button { min-height: 36px; border-color: #9c9b6b; color: #f5cb6b; }
.native-map.schematic-map { background: #19221c; }
.field-map :deep(.object-text-label) { background: #1d271f; border: 1px solid #718564; color: #e8eadf; box-shadow: none; font-size: 11px; font-weight: 500; padding: 2px 4px; pointer-events: none; }
.field-map :deep(.object-text-label:before) { display: none; }
.field-map .copy-coords { min-height: 32px; padding: .25rem .5rem; margin-left: .5rem; font-size: .75rem; }
.layer-panel, .personal-panel { display: grid; gap: .7rem; }
.category-list, .object-results { display: grid; gap: .25rem; padding: .2rem; max-height: 43vh; overflow-y: auto; }
.field-map .category-row { display: flex; align-items: center; gap: .55rem; min-height: 44px; cursor: pointer; border-bottom: 1px solid #49533f; }
.field-map .category-row input { width: 18px; min-height: 18px; height: 18px; accent-color: #c3cc91; flex: 0 0 18px; }
.category-dot { flex: 0 0 12px; height: 12px; border-radius: 50%; border: 1px solid #c3cc91; }
.tier-legend { display: flex; flex-wrap: wrap; gap: .5rem; }
.tier-legend li { display: flex; align-items: center; gap: .25rem; font-size: .75rem; }
.category-row small { margin-left: auto; color: #b8c0ab; }
.object-results button { width: 100%; }
@media (min-width: 880px) {
  .map-grid:not(.panel-closed) { grid-template-columns: minmax(0,1fr) minmax(260px,310px); }
  .marker-panel { max-height: calc(100dvh - 170px); min-height: 440px; overflow-y: auto; align-self: start; }
}
@media (max-width: 879px) {
  .field-map { padding: .6rem; }
  .native-map { height: max(380px, 60dvh); }
  .marker-panel { grid-row: 2; }
}

</style>
