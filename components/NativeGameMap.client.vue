<template>
  <section class="field-map" aria-labelledby="field-map-title">
    <div class="field-heading">
      <div>
        <p class="eyebrow">DayZ Helper / Field Kit</p>
        <h2 id="field-map-title">Личная карта</h2>
      </div>
      <span class="status-chip">{{ imageUrl ? 'Локальное изображение' : 'Координатная сетка' }}</span>
    </div>
    <p class="field-alert">
      {{ imageUrl
        ? 'Импортированное вами изображение. Точность определяется заданной шириной и высотой; геопривязка не проверена.'
        : 'Это условная координатная сетка, НЕ география DayZ. Загрузите разрешённое изображение карты, чтобы использовать его как фон.' }}
      Метки сохраняются только в вашем браузере.
    </p>

    <div class="field-controls">
      <label>Регион
        <select v-model="terrainId" aria-label="Регион">
          <option v-for="terrain in dayzTerrains" :key="terrain.id" :value="terrain.id">{{ terrain.label }}</option>
        </select>
      </label>
      <label>Ширина (X), ед.
        <input v-model.number="draftWidth" type="number" min="1" max="100000" />
      </label>
      <label>Высота (Y), ед.
        <input v-model.number="draftHeight" type="number" min="1" max="100000" />
      </label>
      <button type="button" class="field-secondary" @click="applyExtent">Применить размеры</button>
    </div>
    <div class="asset-toolbar">
      <label class="file-label">Своё изображение (PNG, JPEG, WebP)
        <input type="file" accept="image/png,image/jpeg,image/webp" @change="importImage" />
      </label>
      <button v-if="imageUrl" type="button" class="field-secondary" @click="removeImage">Убрать фон</button>
      <button type="button" class="field-secondary" @click="fitMap">Вся область</button>
    </div>
    <p class="field-note">Размеры должны соответствовать координатам на вашем изображении. Дистанция в условных единицах; в метрах только если вы задали размеры в метрах. Фон не отправляется и не сохраняется после перезагрузки.</p>
    <p v-if="notice" role="status" class="field-notice">{{ notice }}</p>

    <div class="map-grid">
      <div class="map-frame">
        <div ref="mapElement" class="native-map" aria-label="Интерактивная личная карта" tabindex="0"></div>
        <div class="map-caption">X → восток · Y → север · Нажмите на поле для выбора координат</div>
      </div>
      <aside class="marker-panel">
        <form @submit.prevent="addMarker" class="marker-form">
          <h3>Новая метка</h3>
          <label>Название
            <input v-model.trim="markerLabel" maxlength="80" placeholder="Например, лагерь" required />
          </label>
          <div class="coords">
            <label>X
              <input v-model.number="markerX" type="number" min="0" :max="personal.extent.width" required />
            </label>
            <label>Y
              <input v-model.number="markerY" type="number" min="0" :max="personal.extent.height" required />
            </label>
          </div>
          <button type="submit" class="field-primary">Добавить метку</button>
        </form>

        <div class="marker-list">
          <label>Найти метку
            <input v-model="search" type="search" placeholder="По названию" />
          </label>
          <p class="field-note">{{ filteredMarkers.length }} из {{ personal.markers.length }} меток</p>
          <ul v-if="filteredMarkers.length">
            <li v-for="mark in filteredMarkers" :key="mark.id">
              <button type="button" class="marker-focus" @click="focusMarker(mark)">
                <strong>{{ mark.label }}</strong>
                <span>X {{ mark.x }} · Y {{ mark.y }}</span>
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
          <output class="distance" aria-live="polite">{{ distance === null ? '—' : distance.toLocaleString('ru-RU', { maximumFractionDigits: 1 }) + ' ед.' }}</output>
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
import { blankMap, markerDistance, parsePersonalMap, validExtent, type PersonalMarker } from '~/utils/native-map'

const terrainId = ref<(typeof dayzTerrains)[number]['id']>('chernarus')
const personal = ref(blankMap())
const mapElement = ref<HTMLDivElement | null>(null)
const markerLabel = ref('')
const markerX = ref(0)
const markerY = ref(0)
const draftWidth = ref(10000)
const draftHeight = ref(10000)
const search = ref('')
const fromId = ref('')
const toId = ref('')
const notice = ref('')
const imageUrl = ref('')
let map: L.Map | undefined
let grid: L.LayerGroup | undefined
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
const bounds = () => L.latLngBounds([0, 0], [personal.value.extent.height, personal.value.extent.width])
const storageKey = () => 'dayz-native-map-v1:' + terrainId.value
const inside = (x: number, y: number) => Number.isFinite(x) && Number.isFinite(y) && x >= 0 && y >= 0 && x <= personal.value.extent.width && y <= personal.value.extent.height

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
  } catch {
    personal.value = blankMap()
    notice.value = 'Локальное хранилище недоступно.'
  }
  draftWidth.value = personal.value.extent.width
  draftHeight.value = personal.value.extent.height
  markerX.value = 0
  markerY.value = 0
  fromId.value = ''
  toId.value = ''
  search.value = ''
}

function fitMap() {
  map?.fitBounds(bounds(), { padding: [14, 14] })
}

function drawGrid(shouldFit = false) {
  if (!map || !grid) return
  const { width, height } = personal.value.extent
  grid.clearLayers()
  const lineStyle = { color: '#808c69', weight: 1, opacity: imageUrl.value ? 0.26 : 0.65, interactive: false }
  for (let i = 0; i <= 10; i++) {
    L.polyline([[0, width * i / 10], [height, width * i / 10]], lineStyle).addTo(grid)
    L.polyline([[height * i / 10, 0], [height * i / 10, width]], lineStyle).addTo(grid)
  }
  map.setMaxBounds(bounds().pad(0.35))
  if (imageLayer) imageLayer.setBounds(bounds())
  if (shouldFit) fitMap()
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
      .on('click', () => { markerX.value = mark.x; markerY.value = mark.y })
      .addTo(markerLayer)
  }
  if (fromMarker.value && toMarker.value && inside(fromMarker.value.x, fromMarker.value.y) && inside(toMarker.value.x, toMarker.value.y)) {
    L.polyline([[fromMarker.value.y, fromMarker.value.x], [toMarker.value.y, toMarker.value.x]], { color: '#f5cb6b', dashArray: '5 8', interactive: false }).addTo(markerLayer)
  }
}

function applyExtent() {
  if (!validExtent(draftWidth.value) || !validExtent(draftHeight.value)) {
    notice.value = 'Укажите ширину и высоту от 1 до 100 000.'
    return
  }
  if (personal.value.markers.some(mark => mark.x > draftWidth.value || mark.y > draftHeight.value)) {
    notice.value = 'Новые размеры не охватывают все метки. Увеличьте размеры или удалите метки вне новой области.'
    return
  }
  personal.value.extent = { width: draftWidth.value, height: draftHeight.value }
  notice.value = 'Размеры изменены.'
  save()
  drawGrid(true)
  drawMarkers()
}

function addMarker() {
  if (!markerLabel.value || !inside(markerX.value, markerY.value)) {
    notice.value = 'Введите название и координаты внутри области.'
    return
  }
  if (personal.value.markers.length >= 1000) {
    notice.value = 'Достигнут предел в 1000 меток для региона.'
    return
  }
  personal.value.markers.push({ id: crypto.randomUUID(), label: markerLabel.value.slice(0, 80), x: markerX.value, y: markerY.value })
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

function removeImage() {
  imageLayer?.remove()
  imageLayer = undefined
  if (imageUrl.value) URL.revokeObjectURL(imageUrl.value)
  imageUrl.value = ''
  drawGrid()
}
function importImage(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file || !map) return
  if (!['image/png', 'image/jpeg', 'image/webp'].includes(file.type) || file.size > 15 * 1024 * 1024) {
    notice.value = 'Выберите PNG, JPEG или WebP размером до 15 МБ.'
    return
  }
  removeImage()
  const url = URL.createObjectURL(file)
  imageUrl.value = url
  imageLayer = L.imageOverlay(url, bounds(), { opacity: 0.95 })
    .on('error', () => {
      if (imageUrl.value !== url) return
      removeImage()
      notice.value = 'Не удалось прочитать изображение.'
    })
    .addTo(map)
  imageLayer.bringToBack()
  drawGrid()
  fitMap()
  notice.value = 'Добавлено локальное изображение.'
}

watch(terrainId, () => {
  removeImage()
  notice.value = ''
  load()
  drawGrid(true)
  drawMarkers()
})
watch([filteredMarkers, fromId, toId], drawMarkers)

onMounted(() => {
  load()
  if (!mapElement.value) return
  map = L.map(mapElement.value, {
    crs: L.CRS.Simple,
    minZoom: -12,
    maxZoom: 4,
    zoomSnap: 0.25,
    zoomDelta: 0.5,
    attributionControl: false,
  })
  grid = L.layerGroup().addTo(map)
  markerLayer = L.layerGroup().addTo(map)
  map.on('click', event => {
    const x = Math.round(event.latlng.lng)
    const y = Math.round(event.latlng.lat)
    if (inside(x, y)) {
      markerX.value = x
      markerY.value = y
    }
  })
  drawGrid(true)
  drawMarkers()
  if (typeof ResizeObserver !== 'undefined') {
    observer = new ResizeObserver(() => map?.invalidateSize())
    observer.observe(mapElement.value)
  }
})
onBeforeUnmount(() => {
  observer?.disconnect()
  removeImage()
  map?.remove()
  map = undefined
  grid = undefined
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
.asset-toolbar { display: flex; align-items: flex-end; justify-content: flex-start; gap: .65rem; flex-wrap: wrap; margin-top: .75rem; }
.asset-toolbar .file-label { flex: 1 1 15rem; }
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
.marker-list ul { display: grid; gap: .35rem; max-height: 14rem; overflow: auto; margin: .5rem 0; padding: .1rem; }
.marker-list li { display: grid; grid-template-columns: minmax(0,1fr) 44px; gap: .35rem; }
.marker-focus { text-align: left; min-width: 0; display: grid; gap: .25rem; overflow-wrap: anywhere; }
.marker-focus span { font-size: .75rem; color: #b8c0ab; }
.distance { color: #f5cb6b; font-size: 1.3rem; font-weight: 700; }
.field-map :deep(.leaflet-container a) { color: #1b261a; }
@media (min-width: 880px) { .map-grid { grid-template-columns: minmax(0,1fr) minmax(220px,290px); } }
</style>
