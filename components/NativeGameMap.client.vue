<template>
  <section class="field-map" :class="{'neutral-view':mapMode==='cartographic'}" aria-labelledby="field-map-title">
    <div v-show="!immersive" class="workspace-header">
      <div class="field-heading">
        <h1 id="field-map-title">Карта DayZ</h1>
        <span class="workspace-region-chip">{{ terrain.label }}</span>
      </div>
      <div class="workspace-actions" role="group" aria-label="Навигация карты">
        <button type="button" class="icon-action" aria-label="Вся область" title="Вся область" @click="fitMap"><LocateFixed aria-hidden="true"/><span>Вся область</span></button>
        <button type="button" class="icon-action" aria-label="Ссылка на карту" title="Ссылка на карту" @click="shareView(false)"><Share2 aria-hidden="true"/><span>Ссылка</span></button>
        <button ref="workspaceFullscreenButton" type="button" class="icon-action" :aria-label="immersive?'Свернуть карту':'На весь экран'" :title="immersive?'Свернуть карту':'На весь экран'" @click="toggleFullscreen"><Minimize2 v-if="immersive" aria-hidden="true"/><Maximize2 v-else aria-hidden="true"/><span>{{ immersive?'Свернуть':'Экран' }}</span></button>
      </div>
      <p v-if="invalidIngredientLink" class="field-note" role="status">Ссылка на ингредиент CE не распознана. Открыта обычная карта.</p>
      <div class="field-controls">
        <label class="region-control"><span>Регион</span>
          <select v-model="terrainId" aria-label="Регион"><option v-for="terrain in dayzTerrains" :key="terrain.id" :value="terrain.id">{{ terrain.label }}</option></select>
        </label>
        <div class="map-mode" role="group" aria-label="Вид карты">
          <button type="button" :aria-pressed="mapMode==='satellite'" @click="setMapMode('satellite')">Спутник</button>
          <button v-if="terrainId==='livonia'" type="button" :aria-pressed="mapMode==='relief'" @click="setMapMode('relief')">Рельеф</button>
          <button v-if="terrainId==='chernarus'" type="button" :aria-pressed="mapMode==='cartographic'" @click="setMapMode('cartographic')">Картография</button>
          <button type="button" :aria-pressed="mapMode==='schematic'" @click="setMapMode('schematic')">Схема объектов</button>
        </div>
        <label class="map-mode-select"><span>Вид карты</span>
          <select :value="mapMode" aria-label="Вид карты" @change="setMapMode(($event.target as HTMLSelectElement).value as MapMode)">
            <option value="satellite">Спутник</option>
            <option v-if="terrainId==='livonia'" value="relief">Рельеф</option>
            <option v-if="terrainId==='chernarus'" value="cartographic">Картография</option>
            <option value="schematic">Схема объектов</option>
          </select>
        </label>
      </div>
    </div>
    <div ref="mapFrame" class="map-grid" :class="{'panel-closed':!panelOpen,'expanded-map':expandedMap}">
      <div class="map-frame">
        <div class="map-tools">
          <button ref="workspaceFullscreenExit" type="button" class="map-expand-inline icon-action" :aria-label="immersive?'Свернуть':'Развернуть'" @click="toggleFullscreen"><Minimize2 v-if="immersive" aria-hidden="true"/><Maximize2 v-else aria-hidden="true"/></button>
          <button v-if="immersive" type="button" class="icon-action" aria-label="Вся область" title="Вся область" @click="fitMap"><LocateFixed aria-hidden="true"/></button>
          <button v-if="immersive" type="button" class="icon-action" aria-label="Ссылка на карту" title="Ссылка на карту" @click="shareView(false)"><Share2 aria-hidden="true"/></button>
          <div class="panel-quick-tools" role="group" aria-label="Панели карты">
            <button type="button" class="icon-action" aria-label="Поиск на карте" :aria-expanded="panelOpen&&panelTab==='search'" aria-controls="map-panel" @click="togglePanelFor('search',$event)"><Search aria-hidden="true"/><span>Поиск</span></button>
            <button type="button" class="icon-action" aria-label="Слои и метки" :aria-expanded="panelOpen&&panelTab==='layers'" aria-controls="map-panel" @click="togglePanelFor('layers',$event)"><Layers3 aria-hidden="true"/><span>Слои</span><small v-if="activeLayerCount" class="layer-count">{{ activeLayerCount }}</small></button>
          </div>
          <div class="tool-group" role="group" aria-label="Инструменты карты">
            <button type="button" class="icon-action" aria-label="Точка" title="Точка" :aria-pressed="tool==='select'" @click="changeTool('select')"><MousePointer2 aria-hidden="true"/><span>Точка</span></button>
            <button type="button" class="icon-action" aria-label="Маршрут" title="Маршрут" :aria-pressed="tool==='route'" @click="changeTool('route')"><RouteIcon aria-hidden="true"/><span>Маршрут</span></button>
            <button type="button" class="icon-action" aria-label="Радиус" title="Радиус" :aria-pressed="tool==='circle'" @click="changeTool('circle')"><CircleIcon aria-hidden="true"/><span>Радиус</span></button>
          </div>
          <button v-if="tool!=='select'" type="button" class="field-secondary" @click="undoMeasure" :disabled="!measurePoints.length">Назад</button>
          <button v-if="tool!=='select'" type="button" class="field-secondary" @click="clearMeasure" :disabled="!measurePoints.length">Очистить</button>
        </div>
            <div v-if="layerOverrideReason==='shared'" class="workspace-banner"><span>Временные слои из ссылки. Ваши настройки сохранены отдельно.</span><button type="button" @click="returnToMyLayers">Мои слои</button></div>
    <div v-if="lootFilterActive && selectedItem" class="workspace-banner" role="status">
      <span>Временный фильтр местности: {{ selectedItem.id }}. {{ refinedLootActive ? 'Уточнён по контейнерам и Tier.' : 'По категориям Usage.' }} Не показывает реальные позиции предмета.</span>
      <button type="button" @click="lootFilterActive = false">Снять фильтр лута</button>
    </div>
        <div v-if="tool !== 'select'" class="measure-toolbar" role="status">
          {{ tool === 'route' ? 'Добавляйте точки на карту' : 'Нажмите центр, затем край круга' }}
          <button v-if="tool === 'route'" type="button" @click="openRoutePanel">Назвать / сохранить маршрут</button>
          <strong>{{ tool === 'circle' ? 'Радиус: ' : 'Дистанция: ' }}{{ formatMetres(measureTotal) }}</strong>
          <details v-if="tool === 'route' && measurePoints.length" class="route-points">
            <summary>Точки маршрута ({{ measurePoints.length }})</summary>
            <ol>
              <li v-for="(point, index) in routeDraft.points" :key="index">
                <div class="route-point-description">
                  <span>{{ index + 1 }}. X {{ point.x }} · Z {{ point.z }}</span>
                  <span v-if="index > 0" class="route-leg">{{ formatRouteLeg(draftLegs[index - 1]) }}</span>
                  <span v-else>Начало</span>
                </div>
                <button type="button" :aria-label="'Удалить точку маршрута ' + (index + 1)" @click="removeRoutePoint(index)">×</button>
              </li>
            </ol>
          </details>
        </div>
        <div class="map-stage" :class="{ 'schematic-map': mapMode === 'schematic','cartographic-map':mapMode==='cartographic' }">

          <div ref="mapElement" class="native-map" :aria-label="(mapMode === 'cartographic' ? 'Картография: ' : mapMode === 'schematic' ? 'Схема: ' : 'Карта: ') + terrain.label" tabindex="0"></div>
          <div v-if="mapMode === 'relief' && reliefStatus !== 'ready' && tileStatus !== 'ready'" class="map-message">
            <p v-if="reliefStatus === 'loading'" role="status">Загружаем рельеф Ливонии…</p>
            <template v-else>
              <p role="status">Рельеф не загрузился.</p>
              <button type="button" @click="drawRelief">Повторить рельеф</button>
              <button type="button" @click="setMapMode('satellite')">Открыть спутник</button>
            </template>
          </div>
          <div v-if="mapMode === 'satellite' && overlayStatus !== 'ready' && tileStatus !== 'ready'" class="map-message">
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
          <div class="coordinate-strip">
            <span class="coordinate-value"><strong>{{ coordinateSelected?'Точка':'Центр' }}</strong> X {{ displayedMapCoordinates.x }} · Z {{ displayedMapCoordinates.z }} м</span>
            <span class="map-scale" title="Игровые метры на CSS-пиксель">{{ viewMetresPerPixel }} м/px</span>
            <button type="button" class="icon-action copy-coords" aria-label="Копировать X/Z" title="Копировать X/Z" @click="copyCoordinates"><Copy aria-hidden="true"/></button>
            <button type="button" class="icon-action info-action" aria-label="Данные и легенда карты" title="Данные и легенда карты" @click="togglePanelFor('info',$event)"><Info aria-hidden="true"/></button>
          </div>
          <div class="source-strip"><a href="/maps/NOTICE.txt">© Bohemia · ADPL-SA</a><span v-if="mapMode==='cartographic'">CE: вода 3,75 м/яч., {{ rasterRoadPilotEnabled?'пилот 7,5 м/пикс. (не сеть)':'без полной сети дорог' }}</span><span v-else>{{ activePixels }} px · {{ metresPerPixel }} м/px исходник</span></div>
        </div>
        <div v-if="notice&&!panelOpen" role="status" class="map-toast"><span>{{ notice }}</span><button type="button" aria-label="Закрыть уведомление" @click="notice=''"><XIcon aria-hidden="true"/></button></div>
      </div>
      <aside ref="panelElement" v-show="panelOpen" id="map-panel" class="marker-panel" :class="{'sheet-expanded':panelExpanded}" aria-label="Инструменты и слои карты">
        <div class="panel-header">
          <strong tabindex="-1" ref="panelHeading">{{ panelTitles[panelTab] }}</strong>
          <div class="panel-header-actions">
            <button type="button" class="icon-action sheet-size" :aria-label="panelExpanded?'Уменьшить панель':'Развернуть панель'" @click="panelExpanded=!panelExpanded"><ChevronDown v-if="panelExpanded" aria-hidden="true"/><ChevronUp v-else aria-hidden="true"/></button>
            <button type="button" class="icon-action" aria-label="Закрыть панель карты" @click="closePanel()"><XIcon aria-hidden="true"/></button>
          </div>
        </div>
        <div class="panel-tabs" role="group" aria-label="Раздел панели">
          <button v-for="tab in panelTabs" :key="tab.id" type="button" :aria-pressed="panelTab===tab.id" @click="switchPanelTab(tab.id)">{{ tab.label }}</button>
        </div>
        <div v-if="notice" class="panel-notice" role="status"><span>{{ notice }}</span><button type="button" class="icon-action" aria-label="Закрыть уведомление" @click="notice=''"><XIcon aria-hidden="true"/></button></div>
        <div ref="panelScrollElement" class="panel-content">
          <section v-show="panelTab==='search'" class="layer-panel search-panel">
            <h3>Найти объект</h3>
            <div v-if="isQuickSearchRegion(terrainId)" class="search-scope" role="group" aria-label="Область поиска">
              <button type="button" :aria-pressed="quickSearchActive" @click="searchScope='quick'">Быстрый поиск</button>
              <button type="button" :aria-pressed="!quickSearchActive" @click="searchScope='full'">Все объекты</button>
            </div>
            <p v-if="!quickSearchActive && dataStatus==='loading'" class="field-note" role="status">Загружаем данные объектов…</p>
            <p v-else-if="!quickSearchActive && dataStatus==='error'" class="field-note">Объекты временно недоступны. <button type="button" @click="loadData">Повторить</button></p>
            <template v-else>
            <label>{{ quickSearchActive?(quickSearchHasAreas(terrainId)?'Район, вода, топливо или событие':'Топливо, водная инфраструктура или событие'):'Поиск по объектам' }}
              <input ref="objectSearchInput" v-model.trim="objectQuery" type="search" :placeholder="quickSearchActive?(terrainId==='chernarus'?'Солнечный, вода, заправка…':terrainId==='livonia'?'Тополин, вода, заправка…':'Заправка, водная инфраструктура…'):'Название или тип объекта'" />
            </label>
            <p v-if="objectQuery && objectQuery.length < 2" class="field-note">Введите не менее двух символов.</p>
            <p v-if="viewportError" class="field-note" role="status">Не удалось обновить видимые объекты. <button type="button" @click="retryViewport">Повторить загрузку</button></p>
            <template v-if="quickSearchActive">
              <p class="field-note"><template v-if="quickSearchHasAreas(terrainId)">Существующие ориентиры спавна и настроенные объекты CE; наличие ресурсов или событий не гарантировано.</template><template v-else>В быстром индексе только настроенные объекты и возможные события CE, без подтверждённых названий районов спавна и колонок. Водная инфраструктура не питьевой источник; наличие ресурсов и событий не гарантировано. Это не означает отсутствия воды в игре.</template></p>
              <p v-if="objectQuery.length>=2 && quickStatus==='loading'" class="field-note" role="status">Загружаем быстрый индекс…</p>
              <p v-else-if="objectQuery.length>=2 && quickStatus==='error'" class="field-note" role="status">Быстрый индекс недоступен. <button type="button" @click="loadQuickSearch">Повторить</button></p>
              <div v-else-if="objectQuery.length>=2 && quickStatus==='ready'" class="quick-result-groups">
                <div v-if="!quickGroups.length" class="quick-empty">
                  <p class="field-note">Ничего не найдено в быстром индексе.</p>
                  <button type="button" class="field-primary" @click="searchAllObjects">Искать по всем объектам</button>
                </div>
                <template v-else>
                  <p class="field-note">Прямая дистанция от центра карты (не положение игрока).</p>
                  <section v-for="group in quickGroups" :key="group.kind" :data-search-group="group.kind">
                    <h4>{{ quickSearchGroupLabel[group.kind] }}</h4>
                    <ul class="object-results">
                      <li v-for="hit in group.hits" :key="hit.id">
                        <button type="button" class="marker-focus" @click="focusQuickObject(hit)">
                          <strong>{{ hit.title }}</strong>
                          <span>{{ quickSearchEntryDescription(terrainId,hit) }}</span>
                          <span>X {{ hit.point.x }} · Z {{ hit.point.z }} · {{ Math.round(hit.distance) }} м</span>
                        </button>
                      </li>
                    </ul>
                  </section>
                </template>
              </div>
            </template>
            <template v-else>
              <p v-if="(vectorMode || overviewMode) && !fullDataReady" class="field-note">Поиск по всему региону загружает полный индекс объектов.</p>
              <p v-if="fullLoading && objectQuery.length >= 2" class="field-note" role="status">Загружаем полный индекс для поиска…</p>
              <p v-if="fullError && objectQuery.length >= 2" class="field-note" role="status">Полный индекс недоступен. <button type="button" @click="ensureFullData">Повторить поиск</button></p>
              <template v-if="objectQuery.length >= 2 && fullDataReady">
                <p class="field-note">Сначала точность совпадения, затем прямая дистанция от центра карты (не положение игрока). Настроенные точки CE, не гарантия наличия ресурсов, транспорта или события.</p>
                <p v-if="objectMatches.length > objectResults.length" class="field-note">Показано {{ objectResults.length }} из {{ objectMatches.length }} совпадений.</p>
                <ul class="object-results">
                  <li v-for="hit in objectResults" :key="hit.sourceIndex">
                    <button type="button" class="marker-focus" @click="focusObject(hit.point)">
                      <strong>{{ hit.point.displayLabel??hit.point.label }}</strong>
                      <span>{{ categoryById.get(hit.point.category)?.label }}</span>
                      <span>X {{ hit.point.x }} · Z {{ hit.point.z }} · {{ Math.round(hit.distance) }} м</span>
                    </button>
                  </li>
                  <li v-if="!objectResults.length" class="field-note">Ничего не найдено.</li>
                </ul>
              </template>
            </template>
            </template>
        <form @submit.prevent="goToCoordinates" class="marker-form">
          <h3>Перейти по координатам</h3>
          <label>X / Z (м)
            <input v-model.trim="coordinateInput" inputmode="text" placeholder="Например, 13575, 6480" :aria-invalid="!!coordinateError" :aria-describedby="coordinateError ? 'coordinate-help coordinate-error' : 'coordinate-help'" @input="coordinateError = ''" @paste="onCoordinatePaste" />
          </label>
          <p id="coordinate-help" class="field-note">X — восток, Z — север, игровое расстояние в метрах (0–{{ terrain.size }}). Это не GPS-сетка: автоматического перевода показаний GPS нет. Дробные метры вводите через точку. Выберите регион из заголовка маршрута и вставьте одну строку точки или X 13391.9 · Z 6276.5.</p>
          <p v-if="coordinateError" id="coordinate-error" role="status" class="field-note">{{ coordinateError }}</p>
          <div class="layer-actions"><button type="submit" class="field-primary">Перейти</button><button type="button" @click="useCurrentCenter">Вставить центр карты</button></div>
        </form>
            <template v-if="enabledReferences.length&&referenceStatus==='ready'">
              <label>Поиск по справочным точкам
                <input v-model.trim="referenceQuery" type="search" placeholder="Название ориентира / триггера" />
              </label>
              <ul v-if="referenceQuery.length>=2" class="object-results">
                <li v-for="point in referenceResults" :key="point.kind+point.id"><button type="button" class="marker-focus" @click="focusReference(point)"><strong>{{ point.label }}</strong><span>{{ referenceLegend.find(entry=>entry.id===point.kind)?.label }} · X {{ point.x }} · Z {{ point.z }}</span></button></li>
                <li v-if="!referenceResults.length" class="field-note">Справочные точки не найдены.</li>
              </ul>
            </template>
          </section>
          <section v-show="panelTab==='info'" class="layer-panel info-panel">
            <h3>Данные и легенда</h3>
            <p class="field-note">Карта независима от XAM. Подложка и открытые данные имеют собственные ограничения; не показаны неподтверждённые дороги, высоты и контуры зданий.</p>
    <div v-if="sharedUrl" class="share-box">
      <label>Ссылка на текущий вид (без личных меток)
        <input :value="sharedUrl" readonly @focus="($event.target as HTMLInputElement).select()" />
      </label>
      <button type="button" @click="shareView(true)">Ссылка со слоями</button>
      <button type="button" @click="sharedUrl = ''">Закрыть</button>
    </div>

    <div class="resolution-note" role="status">
      <template v-if="mapMode === 'satellite'">
        {{ tileStatus === 'ready' ? 'Тайловая подложка' : detailStatus === 'ready' ? 'Подложка максимального качества' : 'Обзорная подложка' }} {{ activePixels }} × {{ activePixels }} px · {{ metresPerPixel }} м/px. Масштаб ограничен её разрешением.
        <span v-if="tileStatus === 'loading'">Загружаем видимые тайлы…</span>
        <button v-if="tileStatus==='error'" type="button" @click="retryRasterTiles">Повторить тайлы</button>
        <span v-if="detailStatus === 'loading'">Загружаем чёткую подложку…</span>
        <button v-if="detailStatus === 'error'" type="button" @click="loadDetail">Повторить улучшение</button>
        <button v-if="atSatelliteLimit && detailStatus !== 'loading'" type="button" @click="setMapMode(terrainId==='chernarus'?'cartographic':'schematic')">Приблизить объекты</button>
      </template>
      <template v-else-if="mapMode === 'relief'">
        Относительный рельеф Ливонии · {{ activePixels }} × {{ activePixels }} px · {{ metresPerPixel }} м/px. Без абсолютных высот и дорог.
        <span v-if="tileStatus === 'loading'">Загружаем видимые тайлы рельефа…</span>
        <button v-if="tileStatus==='error'" type="button" @click="retryRasterTiles">Повторить тайлы</button>
      </template>
      <template v-else-if="mapMode==='cartographic'">
        <span>Картография CE · вода 3,75 м/ячейку. Без снимка, высот и полной сети дорог.</span>
      </template>
      <template v-else>
        <span>{{ layerOverrideReason==='cartographic' ? 'Картография Черноруси (ориентировочные оси CE)' : 'Схема CE' }} · подложка {{ schematicContext ? (tileStatus === 'ready' ? 'тайлы · ' : 'растр · ') + activePixels + ' px · ' + metresPerPixel + ' м/px' : 'выключена' }}. Приближение не добавляет деталей снимка.</span>
        <button v-if="terrainId==='chernarus'" class="carto-switch" type="button" @click="setMapMode('cartographic')">Чёткая картография</button>
        <button type="button" :aria-pressed="schematicContext" @click="schematicContext=!schematicContext">{{ schematicContext ? 'Скрыть подложку' : 'Показать подложку' }}</button>
        <span v-if="schematicContext && tileStatus==='error'" class="schematic-fallback-status">Тайлы недоступны; {{ overlayStatus === 'ready' ? 'показан резервный растр.' : 'загрузка резервной подложки.' }} <button type="button" @click="retrySchematicContext">Повторить</button></span>
      </template>
    </div>
          <span v-if="rasterRoadPilotEnabled&&isVectorMap" class="axis-caption"><span class="road-pilot-sample" aria-hidden="true"></span> Охристый пунктир — местная приблизительная трассировка видимых дорожных полос по растру (7,5 м/пикс.), не сеть дорог.</span>
          <span v-if="mapMode==='cartographic'&&ceOriginsEnabled" class="axis-caption">Нейтральный фон · серые точки — центры объектов CE, не здания.</span>
          <span v-if="terrainId==='chernarus' && enabledClusters.some(k=>k==='path'||k==='rail')" class="axis-caption">Пунктир CE — ориентировочные оси, не трассы.</span>
          <details v-if="estimatedEnabled && estimatedMeta" class="map-legend">
            <summary>Легенда оценки Y объектов (не высота земли)</summary>
            <div class="estimated-gradient" aria-hidden="true"></div>
            <div class="estimated-labels"><span>Ниже</span><span>Выше</span></div>
            <p class="field-note">Относительные цвета внутри региона; прозрачность — недостаточная либо меньшая локальная поддержка образцами.</p>
          </details>
          <details v-if="lootExtentsEnabled&&lootExtentStatus==='ready'" class="map-legend">
            <summary><span class="loot-extent-legend-sample" aria-hidden="true"></span> Области центров лута CE</summary>
            <p class="field-note">Пунктирная оболочка центров лута (не стены или контур здания). Не гарантия появления предмета.</p>
          </details>
          <details v-if="buildingEnabled && buildingStatus === 'ready'" class="map-legend">
            <summary><span class="building-legend-sample" aria-hidden="true"></span> Ориентировочные габариты зданий (2019)</summary>
            <p class="field-note">Пунктирный прямоугольник — исторический приблизительный габарит проверенного класса. Не план помещений или измеренный современный контур.</p>
          </details>
          <details v-if="enabledClusters.length" class="map-legend">
            <summary>Легенда растительности и инфраструктуры CE</summary>
            <ul><li v-for="entry in clusterLegend.filter(item => enabledClusters.includes(item.id))" :key="entry.id"><span class="category-dot" :style="{ backgroundColor: entry.color }" aria-hidden="true"></span>{{ entry.label }}</li></ul>
            <p class="field-note">{{ clusterViewMode === 'summary' ? 'Агрегированные ячейки, не границы покрытия.' : 'Точные центры размещения и ячейки растительности.' }} Дорожные фрагменты и ориентировочные оси образцов CE не образуют полную связанную сеть.</p>
          </details>
          <details v-if="activeLegend.length" class="map-legend">
            <summary>Легенда активных слоёв · числа на карте обозначают группы объектов</summary>
            <ul>
              <li v-for="category in activeLegend.slice(0, 10)" :key="category.id">
                <span class="poi-legend-icon" :class="'poi-shape-' + poiShape(category.id)" :style="{ backgroundColor: validPoiColor(category.color) }"><img :src="poiIcon(category.id)" alt="" aria-hidden="true" /></span>{{ category.label }}
              </li>
            </ul>
            <p v-if="activeLegend.length > 10" class="field-note">Остальные категории можно посмотреть в панели «Слои».</p>
          </details>
            <a href="/maps/NOTICE.txt" class="field-note">Источники и лицензии карты © Bohemia Interactive · ADPL-SA</a>
          </section>
        <section v-show="panelTab === 'layers'" class="layer-panel">
          <div v-if="terrainId==='chernarus'" class="natural-panel cartography-panel">
            <h3>Картография Черноруси</h3>
            <div class="layer-actions">
              <button type="button" :aria-pressed="layerOverrideReason==='cartographic'" @click="applyCartographicPreset()">Картографический набор</button>
              <button v-if="layerOverride!==null" type="button" @click="returnToMyLayers">Мои слои</button>
            </div>
            <label class="category-row"><input v-model="rasterRoadPilotEnabled" type="checkbox" /><span class="road-pilot-sample" aria-hidden="true"></span> Ориентировочные дороги со снимка (пилот)</label>
            <p class="field-note">Независимо прослеженные участки Черноруси, центры исходных пикселей 7,5 м. Пробелы сохранены, нет полной сети, ширины или гарантии проходимости.</p>
            <p v-if="rasterRoadPilotEnabled&&!isVectorMap" class="field-note">Показано в Картографии или Схеме объектов.</p>
            <p v-else-if="rasterRoadPilotEnabled&&roadPilotStatus==='loading'" class="field-note">Загружаем пилотную трассировку…</p>
            <p v-else-if="rasterRoadPilotEnabled&&roadPilotStatus==='error'" class="field-note">Трассировка недоступна. <button type="button" @click="retryRoadPilot">Повторить дороги</button></p>
            <div v-else-if="rasterRoadPilotEnabled&&roadPilotStatus==='ready'" class="layer-panel">
              <p class="field-note">Пилот загружен · всего участков: {{ roadPilotTotal }}.</p>
              <p v-if="roadPilotVisible===0" data-testid="road-pilot-viewport" class="field-note" role="status">В этом окне нет участков пилота. Это участок карты без пилотной трассировки, а не ошибка загрузки.</p>
              <p v-else-if="roadPilotVisible!==null" data-testid="road-pilot-viewport" class="field-note" role="status">Участков пилота в этом окне: {{ roadPilotVisible }} из {{ roadPilotTotal }}.</p>
              <label>Посмотреть проверенную область
                <select v-model="roadPilotArea" aria-label="Район трассировки"><option v-for="area in roadPilotAreas" :key="area.id" :value="area.id">{{ area.label }}</option></select>
              </label>
              <div class="layer-actions"><button type="button" @click="focusRoadPilot">К району пилота</button></div>
            </div>
            <label class="category-row"><input v-model="ceOriginsEnabled" type="checkbox" /> Серые центры объектов CE</label>
            <p class="field-note">Точные опубликованные центры классов объектов, не контуры строений. Видны при приближении картографии.</p>
            <label class="category-row"><input v-model="lootExtentsEnabled" type="checkbox" /> Области центров лута CE (не контуры зданий)</label>
            <p class="field-note">Ориентированные оболочки настроенных точек лута, не стены, не план помещений и не гарантия появления предмета. <a href="/maps/LOOT-EXTENTS-NOTICE.txt" target="_blank" rel="noopener noreferrer">Источник</a>.</p>
            <p v-if="lootExtentsEnabled && (!isVectorMap || mapZoom<0)" class="field-note">Приблизьте картографию или схему для областей лута.</p>
            <p v-else-if="lootExtentsEnabled && lootExtentStatus==='loading'" class="field-note">Загружаем видимые области…</p>
            <p v-else-if="lootExtentsEnabled && lootExtentStatus==='error'" class="field-note">Области недоступны. <button type="button" @click="retryLootExtents">Повторить области</button></p>
            <p v-else-if="lootExtentsEnabled && lootExtentStatus==='ready'" class="field-note">{{ lootExtentVisible }} областей в видимой части.</p>
            <label class="category-row"><input v-model="spawnLabelsEnabled" type="checkbox" /> Именованные районы спавна CE</label>
            <p v-if="spawnLabelsEnabled&&spawnAnchorStatus==='error'" class="field-note">Названия недоступны. <button type="button" @click="loadSpawnAnchors">Повторить названия</button></p>
            <p class="field-note">Ориентиры и районы появления закреплены на реальных точках источников, не центры поселений. Тропы и рельсы: отдельные ориентировочные оси образцов CE, не точная геометрия и не связанная сеть.</p>
          </div>
          <div class="natural-panel object-layer-panel">
          <h3>Слои объектов</h3>
          <p v-if="dataStatus === 'loading'" class="field-note" role="status">Загружаем данные объектов…</p>
          <p v-else-if="dataStatus === 'error'" class="field-note" role="status">Объекты временно недоступны. Подложка и метки работают. <button type="button" @click="loadData">Повторить</button></p>
          <template v-else>
            <p v-if="overviewMode" class="field-note" data-testid="point-overview-status">Быстрый обзор основных категорий. Дополнительные объекты загружаются по мере выбора слоёв и приближения.</p>
            <p v-if="overviewNeedsMore" class="field-note" role="status" data-testid="point-overview-loading">{{ fullError?'Дополнительные объекты недоступны; показаны только загруженные.':'Загружаем дополнительные объекты…' }} <button v-if="fullError" type="button" @click="retryOverviewCoverage">Повторить объекты</button></p>
            <label v-if="data.tierOverlay" class="category-row">
              <input v-model="tiersEnabled" type="checkbox" />
              Зоны лута (Tier)
            </label>
            <ul v-if="data.tierOverlay && tiersEnabled" class="tier-legend">
              <li v-for="tier in data.tierOverlay.legend" :key="tier.label"><span class="category-dot" :style="{ backgroundColor: tier.color }" aria-hidden="true"></span>{{ tier.label }}</li>
            </ul>
            <div class="layer-actions" role="group" aria-label="Наборы слоёв">
              <button v-for="preset in layerPresets" :key="preset.label" type="button" @click="applyPreset(preset.ids)">{{ preset.label }}</button>
              <button type="button" @click="enabledCategories = []">Скрыть все</button>
            </div>
            <label>Фильтр слоёв<input v-model.trim="layerQuery" type="search" placeholder="Например, вода или полиция" /></label>
            <ul class="category-list">
              <li v-for="category in filteredLayerCategories" :key="category.id">
                <label class="category-row">
                  <input v-model="enabledCategories" type="checkbox" :value="category.id" />
                  <span class="poi-legend-icon" :class="'poi-shape-' + poiShape(category.id)" :style="{ backgroundColor: validPoiColor(category.color) }"><img :src="poiIcon(category.id)" alt="" aria-hidden="true" /></span>
                  <span>{{ category.label }}</span><small>{{ category.count.toLocaleString('ru-RU') }}</small>
                </label>
              </li>
            </ul>
            <p v-if="!filteredLayerCategories.length" class="field-note">Слои с этим названием не найдены.</p>
            <p class="field-note" role="status">{{ visibleCount.toLocaleString('ru-RU') }} объектов в области просмотра · {{ renderedCount.toLocaleString('ru-RU') }} значков, из них групп {{ clusterCount }}. {{ clusterCount ? 'Нажимайте группы или приближайте карту для отдельных объектов. ' : '' }}{{ clipped ? 'Показано не более 500 значков; приблизьте карту. ' : '' }}Данные из официальных конфигураций Central Economy (CE), а не прямой эфир сервера: точки не гарантируют наличие предмета или события.</p>
          </template>
          </div>
          <div v-if="terrainId==='chernarus'" class="natural-panel" aria-label="Классификация Usage CE">
            <h3>Классификация Usage CE</h3>
            <label>Маска класса CE
              <select v-model="usageSelection" aria-label="Класс Usage CE">
                <option value="">Не показывать</option>
                <option v-for="choice in ceUsageChoices" :key="choice.id" :value="choice.id">{{ choice.label }}</option>
              </select>
            </label>
            <p v-if="usageSelection" role="status" class="field-note">
              <span class="category-dot" style="background:#8b43b9" aria-hidden="true"></span>
              {{ usageStatus==='ready'?'Маска загружена · фиолетовые ячейки':usageStatus==='error'?'Маска недоступна.':'Загружаем маску…' }}
              <button v-if="usageStatus==='error'" type="button" @click="drawUsageMask">Повторить маску</button>
            </p>
            <p class="field-note">Флаги условий CE, исходные ячейки 3,75 м. Показывается один класс; пересечения сохраняются в отдельных масках. Это не границы населённых пунктов, не контуры местности или зданий, не живой лут. Пустые классы не показаны и не доказывают отсутствие объектов. <a href="/maps/CE-USAGE-NOTICE.txt" target="_blank" rel="noopener noreferrer">Источник</a>.</p>
          </div>
          <div class="natural-panel" aria-label="Природные слои">
            <h3>Природные слои</h3>
            <p v-if="mapMode==='cartographic'&&waterStatus==='ready'" class="field-note">Границы окрашенных ячеек CE, 3,75 м. Не точная береговая съёмка, не полный гидрографический план.</p>
            <p v-else-if="mapMode==='cartographic'&&waterStatus==='error'" class="field-note">Векторные маски недоступны; показан исходный растр при наличии. <button type="button" @click="retryWaterCells">Повторить границы</button></p>
            <p v-if="naturalStatus === 'loading'" class="field-note" role="status">Загружаем перечень природных слоёв…</p>
            <p v-else-if="naturalStatus === 'error'" class="field-note" role="status">Природные слои недоступны. <button type="button" @click="loadNaturalManifest">Повторить</button></p>
            <template v-else-if="availableNatural.length">
              <label v-for="layer in availableNatural" :key="layer.id" class="category-row">
                <input v-model="enabledNatural" type="checkbox" :value="layer.id" />
                <span class="category-dot" :style="{ backgroundColor: layer.color }" aria-hidden="true"></span>
                {{ layer.label }}
              </label>
              <p v-if="naturalFailures.length" class="field-note" role="status">Не удалось загрузить некоторые природные маски. <button type="button" @click="retryNatural">Повторить слои</button></p>
              <p class="field-note">Статические маски официальных данных CE. Водная маска не подтверждает пригодность для питья, снежная не показывает текущую погоду, состояние льда или безопасность маршрута.</p>
            </template>
            <p v-else-if="naturalStatus === 'ready'" class="field-note">Для этого региона нет доступных природных масок.</p>
          </div>
          <details v-if="terrainId !== 'livonia'" class="natural-panel layer-details" aria-label="Оценка высоты объектов CE">
            <summary>Оценка высоты объектов (Y)</summary>
            <label class="category-row">
              <input v-model="estimatedEnabled" type="checkbox" />
              <span class="category-dot" style="background:#b4ad75" aria-hidden="true"></span>
              Слой оценочных высот
            </label>
            <p class="field-note">Экспериментальная интерполяция высоты оснований отдельных игровых объектов CE. Это не измеренная поверхность земли и не топографическая карта.</p>
            <p v-if="estimatedEnabled && estimatedStatus === 'loading'" class="field-note" role="status">Загружаем оценочный слой…</p>
            <p v-if="estimatedEnabled && estimatedStatus === 'error'" class="field-note" role="status">Слой недоступен. <button type="button" @click="loadEstimated">Повторить</button></p>
            <template v-if="estimatedEnabled && estimatedMeta">
              <p class="field-note">Достаточно близких образцов на {{ percent(estimatedMeta.supportedAreaFraction) }} площади, включая сильную поддержку на {{ percent(estimatedMeta.strongAreaFraction) }}. Прозрачные участки — без достаточных образцов.</p>
              <p class="field-note">Проверка по отложенным объектам: 95% поддержанных оценок отличались не более чем на {{ estimatedMeta.holdout.p95AbsM.toLocaleString('ru-RU', { maximumFractionDigits: 1 }) }} м. Это не проверка высоты земли.</p>
              <p class="field-note"><a :href="estimatedMetadataPath" target="_blank" rel="noopener noreferrer">Методика и качество (JSON)</a></p>
            </template>
          </details>
          <div class="natural-panel" aria-label="Растительность и инфраструктура CE">
            <h3>Растительность и инфраструктура</h3>
            <p v-if="clusterStatus === 'loading'" class="field-note" role="status">Загружаем перечень слоёв CE…</p>
            <p v-else-if="clusterStatus === 'error'" class="field-note" role="status">Слои недоступны. <button type="button" @click="loadClusterManifest">Повторить</button></p>
            <template v-else-if="clusterRegion || clusterStatus === 'idle'">
              <label v-for="entry in clusterLegend" :key="entry.id" class="category-row">
                <input v-model="enabledClusters" type="checkbox" :value="entry.id" />
                <span class="category-dot" :style="{ backgroundColor: entry.color }" aria-hidden="true"></span>
                <span>{{ entry.label }}</span><small v-if="clusterRegion">{{ clusterRegion.counts[entry.id].toLocaleString('ru-RU') }}</small>
              </label>
              <label class="category-row">
                <input v-model="exactVegetationEnabled" type="checkbox" />
                <span class="category-dot" style="background:#83ab65" aria-hidden="true"></span>
                Точные точки растительности
              </label>
              <p class="field-note">Отдельные размещения CE — деревья, кусты и остатки растительности. Не кроны и не полный лес. При глубоком приближении заменяют сгруппированную растительность, если оба слоя включены.</p>
              <p v-if="exactVegetationEnabled && !exactVegetationZoom" class="field-note">Приблизьте «Схему объектов» для точных точек.</p>
              <p v-else-if="exactVegetationEnabled && vegetationStatus==='loading'" class="field-note">Загружаем видимые точки растительности…</p>
              <p v-else-if="exactVegetationEnabled && vegetationStatus==='error'" class="field-note">Точные точки недоступны. <button type="button" @click="retryVegetation">Повторить точки</button></p>
              <p v-else-if="exactVegetationEnabled && vegetationStatus==='ready'" class="field-note">{{ vegetationRegionCount ? 'Точные точки видимой области · всего в регионе '+vegetationRegionCount.toLocaleString('ru-RU') : 'В этом регионе нет опубликованных общих точек растительности; плодовые деревья — отдельный слой.' }} <a href="/maps/VEGETATION-NOTICE.txt" target="_blank" rel="noopener noreferrer">Источник</a></p>
              <p v-if="clusterViewStatus === 'loading'" role="status" class="field-note">Загружаем видимую область…</p>
              <p v-else-if="clusterViewStatus === 'error'" role="status" class="field-note">Не удалось загрузить часть слоя. <button type="button" @click="retryClusters">Повторить</button></p>
              <p v-else-if="enabledClusters.length" role="status" class="field-note">{{ clusterViewMode === 'summary' ? 'Группы 256×256 м. Приблизьте для детализации.' : clusterViewMode === 'tiles' ? 'Чёткие векторные тайлы видимой области — исходные фрагменты CE, без соединения.' : 'Точки в пределах видимых ячеек; растительность сгруппирована по 64×64 м.' }}</p>
              <p v-if="clusterTileFallback" class="field-note">Векторные тайлы недоступны; обычный слой CE используется как резерв. <button type="button" @click="retryClusters">Повторить тайлы CE</button></p>
              <p v-if="terrainId==='chernarus'" class="field-note">Тропы и рельсы: короткие пунктирные ориентировочные оси образцов CE вокруг точных центров размещения. Не точные контуры, положение рельсов или дорожная сеть.</p>
              <p class="field-note">Официальные точки размещения из Central Economy. Это не сплошной контур леса и не сеть дорог: показаны точки, проверенные прямые фрагменты и контуры отдельных кривых дорожных моделей при приближении, без соединения между ними. Плодовые деревья не гарантируют наличие плодов.</p>
            </template>
            <p v-else-if="clusterStatus === 'ready'" class="field-note">Для этого региона нет данных размещения.</p>
          </div>
          <details class="natural-panel layer-details" aria-label="Ориентировочные габариты зданий">
            <h3>Габариты зданий (2019)</h3>
            <label class="category-row">
              <input v-model="buildingEnabled" type="checkbox" />
              <span class="building-legend-sample" aria-hidden="true"></span>
              Ориентировочные габариты зданий
            </label>
            <p class="field-note">Проверенная часть исторических прямоугольников 2019 года, сопоставленная с современными игровыми объектами. Это не точные контуры, полноценный план зданий или все здания текущей карты.</p>
            <p v-if="buildingEnabled && mapZoom < -1.25" class="field-note" role="status">Приблизьте карту или выберите «Схема объектов», чтобы увидеть габариты.</p>
            <p v-else-if="buildingEnabled && buildingStatus === 'loading'" class="field-note" role="status">Загружаем исторические габариты…</p>
            <p v-else-if="buildingEnabled && buildingStatus === 'error'" class="field-note" role="status">Данные недоступны для этого региона. <button type="button" @click="retryBuildingBounds">Повторить</button></p>
            <p v-else-if="buildingEnabled && buildingStatus === 'ready'" class="field-note" role="status">{{ buildingVisible }} габаритов в области просмотра из {{ buildingData.length }} проверенных для региона.</p>
          </details>
          <div v-if="seasonalSupported && !seasonalBaseline" class="natural-panel" aria-label="Рождественские события 2026">
            <h3>{{ seasonalArchive ? 'Архив · Рождество 2026' : 'Рождество 2026' }}</h3>
            <label class="category-row">
              <input v-model="seasonalEnabled" type="checkbox" />
              <span class="category-dot" style="background:#90c37e" aria-hidden="true"></span>
              Возможные сезонные позиции
            </label>
            <p class="field-note">🎄 Ёлки · 🛷 Места крушения саней. Период по объявлению: 14.12.2026–11.01.2027, точное время окончания не указано. Это настроенные позиции CE, не сведения о текущем сервере или наличии лута. <a href="https://dayz.com/article/general/christmas-event-2026" target="_blank" rel="noopener noreferrer">Объявление</a> · <a href="/maps/data/seasonal-christmas-2026-NOTICE.txt" target="_blank" rel="noopener noreferrer">Источник и лицензия</a>.</p>
            <p v-if="seasonalEnabled && seasonalStatus==='loading'" role="status" class="field-note">Загружаем сезонные точки…</p>
            <p v-else-if="seasonalEnabled && seasonalStatus==='error'" role="status" class="field-note">Сезонные точки недоступны. <button type="button" @click="loadSeasonal">Повторить</button></p>
            <p v-else-if="seasonalEnabled && seasonalStatus==='ready'" class="field-note">{{ seasonalPoints.filter(p => p.kind==='tree').length }} возможных позиций ёлок · {{ seasonalPoints.filter(p => p.kind==='sleigh').length }} позиций саней.</p>
          </div>
          <div v-if="seasonalBaseline" class="natural-panel" aria-label="Базовые рождественские примеры CE">
            <h3>{{ seasonalArchive ? 'Архив · Базовые примеры CE' : 'Рождество 2026 · Базовые примеры CE' }}</h3>
            <label class="category-row">
              <input v-model="seasonalEnabled" type="checkbox" />
              <span class="category-dot" style="background:#b4bdb4" aria-hidden="true"></span>
              Примеры из стандартной миссии
            </label>
            <p class="field-note">🎄 Ёлки · 🛷 Сани. Координаты из опубликованной стандартной миссии CE, не из сезонного файла позиций. Не подтверждено их совпадение с данными местности или реальными позициями на сервере. Период по объявлению: 14.12.2026–11.01.2027, точное время окончания не указано. <a href="https://dayz.com/article/general/christmas-event-2026" target="_blank" rel="noopener noreferrer">Объявление</a> · <a href="/maps/data/seasonal-christmas-2026-baseline-NOTICE.txt" target="_blank" rel="noopener noreferrer">Источник и лицензия</a>.</p>
            <p v-if="seasonalEnabled && seasonalStatus==='loading'" role="status" class="field-note">Загружаем базовые примеры CE…</p>
            <p v-else-if="seasonalEnabled && seasonalStatus==='error'" role="status" class="field-note">Базовые примеры недоступны. <button type="button" @click="loadSeasonal">Повторить</button></p>
            <p v-else-if="seasonalEnabled && seasonalStatus==='ready'" class="field-note">{{ seasonalPoints.filter(p => p.kind==='tree').length }} примеров ёлок · {{ seasonalPoints.filter(p => p.kind==='sleigh').length }} примеров саней. Не прогноз появления или лута.</p>
          </div>
          <div class="natural-panel" aria-label="Справочные точки разработчиков">
            <h3>Справочные точки</h3>
            <label v-for="entry in referenceLegend" :key="entry.id" class="category-row">
              <input v-model="enabledReferences" type="checkbox" :value="entry.id" />
              <span class="category-dot" :style="{backgroundColor:entry.color}" aria-hidden="true"></span>
              {{ entry.label }}
            </label>
            <p class="field-note">Опубликованные разработчиками ориентиры консоли разработчиков (DPL) и центры подземных триггеров CE (ADPL-SA). Не официальные центры городов, не входы, не маршруты и не полный каталог. Не подтверждают проходимость. <a href="/maps/references/NOTICE.txt" target="_blank" rel="noopener noreferrer">Источники и лицензии</a>.</p>
            <p v-if="referenceStatus==='loading'" class="field-note" role="status">Загружаем выбранные справочные точки…</p>
            <p v-else-if="referenceStatus==='error'" class="field-note" role="status">Справочные точки недоступны. <button type="button" @click="loadReferences">Повторить</button></p>
            <template v-if="enabledReferences.length && referenceStatus==='ready'">
              <p class="field-note">{{ referencePoints.length }} точек доступно в выбранных слоях региона.</p>
            </template>
          </div>
        </section>
        <section v-if="panelTab === 'loot'" class="layer-panel loot-panel" aria-label="Справочник лута">
          <h3>Справочник лута CE</h3>
          <p class="field-note">Официальная ванильная конфигурация выбранной карты. Поиск по игровому имени класса, категории, usage или тегу.</p>
          <p v-if="directIngredientClass" class="field-note" role="status">Точный класс ингредиента: {{ directIngredientClass }} · {{ terrain.label }}. Потенциальные категории лута, не наличие предмета на сервере.</p>
          <p v-if="itemStatus === 'loading'" class="field-note" role="status">Загружаем справочник предметов…</p>
          <p v-else-if="itemStatus === 'error'" class="field-note" role="status">Справочник временно недоступен. <button type="button" @click="loadItems">Повторить</button></p>
          <template v-else-if="itemStatus === 'ready'">
            <label>Предмет
              <input v-model.trim="itemQuery" type="search" placeholder="Например, BandageDressing" @input="leaveExactIngredientLookup" />
            </label>
            <p class="field-note">{{ itemData.items.length.toLocaleString('ru-RU') }} записей конфигурации. {{ directIngredientClass ? 'Точное совпадение класса.' : (itemQuery.length < 2 ? 'Введите не менее двух символов.' : 'Первые 40 совпадений.') }}</p>
            <ul v-if="itemQuery.length >= 2" class="object-results">
              <li v-for="item in itemResults" :key="item.id">
                <button type="button" class="marker-focus" :aria-pressed="selectedItem?.id === item.id" @click="selectItem(item)">
                  <strong>{{ item.id }}</strong>
                  <span>{{ item.category || 'Без категории' }} · {{ item.usages.join(', ') || 'Usage не указан' }}</span>
                </button>
              </li>
              <li v-if="!itemResults.length" class="field-note">{{ directIngredientClass ? 'Точная запись с целевым запасом и категориями CE в текущей ревизии не подтверждена.' : 'Ничего не найдено.' }}</li>
            </ul>
            <div v-if="selectedItem" class="item-card">
              <h3>{{ selectedItem.id }}</h3>
              <dl class="item-details">
                <dt>Категория CE</dt><dd>{{ selectedItem.category || 'Не указана' }}</dd>
                <dt>Usage</dt><dd>{{ selectedItem.usages.join(', ') || 'Не указан' }}</dd>
                <dt>Значения (Value/Tier)</dt><dd>{{ selectedItem.values.join(', ') || 'Не указаны' }}</dd>
                <dt>Теги CE</dt><dd>{{ selectedItem.tags.join(', ') || 'Не указаны' }}</dd>
                <dt>Nominal / Min</dt><dd>{{ selectedItem.nominal }} / {{ selectedItem.min }}</dd>
              </dl>
              <p class="field-note">Nominal и Min — значения конфигурации экономики, а не количество предметов в здании или в текущий момент.</p>
              <a v-if="craftRecipeHref(selectedItem.id)" :href="craftRecipeHref(selectedItem.id) || undefined" target="_blank" rel="noopener noreferrer" class="ce-craft-link">Как изготовить <span>(в новой вкладке)</span></a>
              <p v-if="craftRecipeHref(selectedItem.id)" class="field-note">В справочнике есть проверенный игровой рецепт этого класса. Другие способы получения и наличие на сервере не проверяются.</p>
              <h4>Потенциальные категории лута (широкий Usage)</h4>
              <ul v-if="candidateCategoryNames.length" class="candidate-categories">
                <li v-for="category in candidateCategoryNames" :key="category.id"><span class="poi-legend-icon" :class="'poi-shape-' + poiShape(category.id)" :style="{ backgroundColor: validPoiColor(category.color) }"><img :src="poiIcon(category.id)" alt="" aria-hidden="true" /></span>{{ category.label }}</li>
              </ul>
              <p v-else-if="selectedItem.nominal === 0" class="field-note">Nominal = 0: в этой конфигурации нет стандартного целевого запаса CE. Это не исключает другие механизмы получения предмета.</p>
              <p v-else class="field-note">Нет подтверждённых соответствий Usage с доступными слоями карты. Нельзя достоверно определить места появления.</p>
              <label v-if="canRefineItem" class="category-row">
                <input v-model="refineLoot" type="checkbox" :disabled="dataStatus !== 'ready'" />
                Уточнить по контейнерам и Tier
              </label>
              <p v-if="refineLoot && compatibilityStatus === 'loading'" class="field-note" role="status">Загружаем правила контейнеров CE. До проверки используется широкий фильтр Usage.</p>
              <p v-if="refineLoot && compatibilityStatus === 'error'" class="field-note" role="status">Не удалось подтвердить совпадение версий правил. Доступен только широкий фильтр Usage. <button type="button" @click="loadCompatibility">Повторить правила</button></p>
              <p v-if="refinedLootActive" class="field-note" role="status">Совпали правила {{ refinedCandidateIndexes.size.toLocaleString('ru-RU') }} объектов на карте. {{ refinedCandidateIndexes.size === 0 ? 'Это не исключает другие способы получения предмета. ' : '' }}Исключены неизвестные правила, учтены категория контейнера, Usage группы/области, требуемые теги и точные флаги Value/Tier из areaflags.map. Спавн предмета не подтверждён.</p>
              <ul v-if="refinedLootActive && refinedCategories.length" class="candidate-categories" aria-label="Категории уточнённых объектов">
                <li v-for="category in refinedCategories" :key="category.id"><span class="poi-legend-icon" :class="'poi-shape-' + poiShape(category.id)" :style="{ backgroundColor: validPoiColor(category.color) }"><img :src="poiIcon(category.id)" alt="" aria-hidden="true" /></span>{{ category.label }}</li>
              </ul>
              <button type="button"  :disabled="!(candidateCategoryNames.length || refinedLootActive)" :aria-pressed="lootFilterActive" @click="lootFilterActive = !lootFilterActive">{{ lootFilterActive ? 'Снять временный фильтр' : 'Показать потенциальные категории' }}</button>
              <button v-if="data.tierOverlay && selectedItem.values.some(value => /^tier[1-4]$|^unique$/i.test(value))" type="button" :aria-pressed="tiersEnabled" @click="tiersEnabled = !tiersEnabled">{{ tiersEnabled ? 'Скрыть зоны Tier' : 'Показать зоны Tier' }}</button>
              <p class="field-note">Широкий фильтр показывает категории объектов по Usage. Уточнение проверяет совпадение опубликованных правил контейнеров и точных флагов области CE из areaflags.map, но не моделирует полный игровой спавн, специальные условия, доступность мест или состояние сервера. Цветные зоны Tier — самостоятельный слой, не подтверждение наличия предмета.</p>
            </div>
          </template>
        </section>
        <section v-show="panelTab === 'routes'" class="personal-panel">
          <h3>{{ routeDraft.id ? 'Редактирование маршрута' : 'Новый маршрут' }}</h3>
          <p class="field-note">Точки и маршруты сохраняются в этом браузере для текущего региона. Дистанция по прямым отрезкам, без автоматического поиска дорог. Направление каждого отрезка от предыдущей точки, по часовой стрелке от севера карты (не показание компаса игрока).</p>
          <label>Название маршрута<input v-model.trim="routeDraft.name" :disabled="routeBusy" maxlength="80" placeholder="Например, за припасами" /></label>
          <strong>{{ routeDraft.points.length }} точек · {{ formatMetres(draftDistance) }}</strong>
          <div v-if="routeConflict" data-testid="route-storage-conflict" class="field-note" role="status">
            Данные маршрутов изменились в другой вкладке. Ваш черновик остаётся в этой вкладке; более новые данные не перезаписаны.
            <button type="button" :disabled="routeBusy" @click="refreshRouteData">Обновить список маршрутов</button>
          </div>
          <div v-else-if="routeWriteState === 'unverified'" data-testid="route-storage-status" class="field-note" role="status">
            {{ routeVerificationMessage }}
            <button type="button" :disabled="routeBusy" @click="refreshRouteData">Обновить список маршрутов</button>
          </div>
          <div v-else-if="routeRecoveryPending" data-testid="route-storage-recovery" class="field-note" role="status">
            Список обновлён. Черновики различаются: выберите, какой оставить в хранилище.
            <button type="button" :disabled="routeBusy" @click="retryRouteDraft">Повторить сохранение черновика</button>
            <button type="button" :disabled="routeBusy" @click="loadStoredRouteDraft">Загрузить сохранённый черновик</button>
          </div>
          <p v-else-if="routeWriteState === 'pending'" data-testid="route-storage-status" class="field-note" role="status">Сохранение…</p>
          <div v-else-if="routeWriteState === 'failure'" data-testid="route-storage-status" class="field-note" role="status">
            <template v-if="!routeDraftIsPersisted">Черновик не сохранён. Он остаётся только в этой вкладке. Не закрывайте её до сохранения.
              <button type="button" :disabled="routeBusy" @click="retryRouteDraft">Повторить сохранение черновика</button>
            </template>
            <template v-else>Запись не выполнена. Сохранённые данные не изменены.</template>
            <button type="button" :disabled="routeBusy" @click="refreshRouteData">Обновить список маршрутов</button>
          </div>
          <p v-else-if="routeDirty && routeDraftIsPersisted" data-testid="route-storage-status" class="field-note">Черновик сохранён автоматически. Нажмите «Сохранить маршрут», чтобы обновить список.</p>
          <div class="layer-actions">
            <button type="button" :disabled="routeBusy" :aria-pressed="tool === 'route'" @click="changeTool('route')">Добавлять на карте</button>
            <button type="button" :disabled="routeBusy || routeWriteBlocked || routeDraft.points.length < 2 || !routeDraft.name.trim()" class="field-primary" @click="saveRoute">Сохранить маршрут</button>
            <button type="button" :disabled="routeBusy" @click="newRoute">Новый черновик</button>
          </div>
          <details v-if="routeDraft.points.length" class="route-text-preview">
            <summary>Текст текущего черновика</summary>
            <p class="field-note">Текущий список точек (включая несохранённые изменения), не резервная копия. Текст формируется в браузере; передавайте его только по своему желанию.</p>
            <label>Текст маршрута
              <textarea readonly rows="6" :value="draftText" />
            </label>
            <button type="button" class="route-copy-button" :disabled="routeCopyBusy" @click="copyRouteDraftText">Копировать текст черновика</button>
            <p v-if="routeCopyResult?.text === draftText" class="field-note" role="status">{{ routeCopyResult.message }}</p>
          </details>
          <form class="marker-form" @submit.prevent="submitRoutePoint">
            <h3>{{ routeEditIndex === null ? 'Добавить точку по координатам' : 'Изменить точку ' + (routeEditIndex + 1) }}</h3>
            <div class="coords">
              <label>X<input v-model.number="routeX" :disabled="routeBusy" type="number" min="0" :max="terrain.size" step="any" required /></label>
              <label>Z<input v-model.number="routeZ" :disabled="routeBusy" type="number" min="0" :max="terrain.size" step="any" required /></label>
            </div>
            <button v-if="routeEditIndex === null && coordinateSelected && inside(displayCoordinates.x, displayCoordinates.z)" type="button" :disabled="routeBusy || (routeX === displayCoordinates.x && routeZ === displayCoordinates.z)" @click="applySelectedRouteCoordinates">Взять координаты выбранной точки: X {{ displayCoordinates.x }} · Z {{ displayCoordinates.z }}</button>
            <button type="submit" :disabled="routeBusy">{{ routeEditIndex === null ? 'Добавить точку' : 'Обновить точку' }}</button>
            <button v-if="routeEditIndex !== null" type="button" :disabled="routeBusy" @click="routeEditIndex = null">Отменить изменение точки</button>
          </form>
          <ol class="route-edit-list" v-if="routeDraft.points.length">
            <li v-for="(point, index) in routeDraft.points" :key="index">
              <button type="button" class="marker-focus" :disabled="routeBusy" @click="editRoutePoint(index)">
                <strong>{{ index + 1 }}. X {{ point.x }} · Z {{ point.z }}</strong>
                <span v-if="index" class="route-leg">{{ formatRouteLeg(draftLegs[index - 1]) }}</span>
                <span v-else>Начало</span>
              </button>
              <div class="layer-actions">
                <button type="button" :disabled="routeBusy || index === 0" :aria-label="'Выше точка ' + (index+1)" @click="reorderRoutePoint(index, -1)">↑</button>
                <button type="button" :disabled="routeBusy || index === routeDraft.points.length-1" :aria-label="'Ниже точка ' + (index+1)" @click="reorderRoutePoint(index, 1)">↓</button>
                <button type="button" :disabled="routeBusy" :aria-label="'Убрать точку ' + (index+1)" @click="removeRoutePoint(index)">×</button>
              </div>
            </li>
          </ol>
          <div class="marker-list">
            <h3>Сохранённые маршруты ({{ routeWorkspace.routes.length }})</h3>
            <ul v-if="routeWorkspace.routes.length">
              <li v-for="route in routeWorkspace.routes" :key="route.id">
                <button type="button" class="marker-focus" :disabled="routeBusy" @click="loadRoute(route)">
                  <strong>{{ route.name }}</strong>
                  <span>{{ route.points.length }} точек · {{ formatMetres(routeDistance(route.points)) }}</span>
                </button>
                <button type="button" :disabled="routeBusy || routeWriteBlocked" :aria-label="'Удалить маршрут ' + route.name" @click="deleteRoute(route.id)">×</button>
              </li>
            </ul>
            <p v-else class="field-note">Сохранённых маршрутов пока нет.</p>
          </div>
          <div class="marker-transfer">
            <h3>Резервная копия маршрутов</h3>
            <p class="field-note">Отдельный JSON-файл сохранённых маршрутов этого региона. Черновик, метки и подложка карты не входят в файл. Обработка локальная.</p>
            <div class="layer-actions">
              <button type="button" :disabled="routeBusy || routeConflict || routeWriteState === 'unverified' || !routeWorkspace.routes.length" @click="exportRoutes">Экспорт маршрутов</button>
              <button type="button" :disabled="routeBusy" @click="routeFileInput?.click()">Импорт маршрутов</button>
              <input ref="routeFileInput" :disabled="routeBusy" type="file" accept=".json,application/json" hidden aria-label="Импорт сохранённых маршрутов JSON" @change="previewRouteImport" />
            </div>
            <div v-if="routeImportPlan" class="route-import-preview">
              <p>Проверено: {{ routeImport?.routes.length }} · Новых: {{ routeImportPlan.additions.length }} · Дубликатов: {{ routeImportPlan.duplicates }}</p>
              <p v-if="routeImportPlan.overLimit" class="field-note">Превышен предел 50 маршрутов. Сначала удалите ненужные сохранённые маршруты.</p>
              <div class="layer-actions">
                <button type="button" class="field-primary" :disabled="routeBusy || routeWriteBlocked || routeImportPlan.overLimit || !routeImportPlan.additions.length" @click="applyRouteImport">Добавить маршруты</button>
                <button type="button" :disabled="routeBusy" @click="routeImport = null">Отменить импорт</button>
              </div>
            </div>
            <p v-if="routeTransferStatus" class="field-note" role="status">{{ routeTransferStatus }}</p>
          </div>
        </section>
        <div v-show="panelTab === 'markers'" class="personal-panel">
        <div v-if="markerStorageStatus !== 'ready'" class="marker-transfer" data-testid="marker-storage-status" role="status">
          <p v-if="markerStorageStatus === 'conflict'" class="field-note">Сохранённые метки изменились в другой вкладке. Обновите список перед записью.</p>
          <p v-else-if="markerStorageStatus === 'unverified'" class="field-note">Не удалось проверить актуальность сохранённых меток. Обновите список перед следующей записью.</p>
          <p v-else-if="markerStorageStatus === 'unreadable'" class="field-note">Не удалось прочитать сохранённые метки. Неизвестные данные не будут перезаписаны. Обновите список после восстановления доступа к хранилищу.</p>
          <p v-else class="field-note">Не удалось записать метки в хранилище браузера. Последний сохранённый список не изменён; повторите действие.</p>
          <p class="field-note">Несохранённый черновик и ожидающий импорт остаются только в памяти этой вкладки. Не закрывайте и не перезагружайте её до сохранения.</p>
          <button type="button" :disabled="markerBusy" @click="refreshSavedMarkers">Обновить сохранённые метки</button>
        </div>
        <form @submit.prevent="addMarker" class="marker-form">
          <h3>{{ editingMarker ? 'Редактирование метки' : 'Новая метка' }}</h3>
          <label>Название
            <input ref="markerNameInput" v-model.trim="markerLabel" :disabled="markerBusy" maxlength="80" placeholder="Например, лагерь" required />
          </label>
          <div class="coords">
            <label>X
              <input v-model.number="markerX" :disabled="markerBusy" type="number" step="any" min="0" :max="terrain.size" required />
            </label>
            <label>Z
              <input v-model.number="markerZ" :disabled="markerBusy" type="number" step="any" min="0" :max="terrain.size" required />
            </label>
          </div>
          <template v-if="markerDraftProtected">
            <p class="field-note">Выбор другой точки карты не меняет координаты текущего черновика.</p>
            <button type="button" v-if="coordinateSelected" :disabled="markerBusy || (markerX === displayCoordinates.x && markerZ === displayCoordinates.z)" @click="applySelectedMarkerCoordinates">Использовать выбранную точку: X {{ displayCoordinates.x }} · Z {{ displayCoordinates.z }}</button>
          </template>
          <div v-if="markerEditConflict" class="field-note" data-testid="marker-edit-conflict">
            Исходная метка изменилась или удалена в другой вкладке. Черновик остался только в памяти этой вкладки. Можно добавить его как новую отдельную метку или отменить редактирование.
            <button type="button" :disabled="markerBusy" @click="detachMarkerEdit">Добавить черновик как новую метку</button>
          </div>
          <button type="submit" class="field-primary" :disabled="markerBusy || markerEditConflict || markerStorageBlocked">{{ editingMarker ? "Сохранить метку" : "Добавить метку" }}</button>
          <button v-if="editingMarker" type="button" :disabled="markerBusy" @click="cancelMarkerEdit">Отменить редактирование</button>
          <button v-else-if="markerLabel" type="button" :disabled="markerBusy" @click="resetNewMarkerDraft">Сбросить черновик</button>
        </form>

        <details v-if="legacyMarkers.length" class="legacy-markers">
          <summary>Метки с прежней сетки</summary>
          <p class="field-note">Старая сетка не совпадала с координатами игры. Выберите метку, уточните точку на карте и сохраните её заново.</p>
          <ul>
            <li v-for="mark in legacyMarkers" :key="mark.id">
              <button type="button" class="marker-focus" :disabled="markerBusy" @click="reviewLegacyMarker(mark)">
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
              <div class="layer-actions"><button type="button" :aria-label="'Изменить ' + mark.label" :disabled="markerBusy || markerStorageBlocked" @click="editMarker(mark)">✎</button><button type="button" :aria-label="'Добавить к маршруту ' + mark.label" @click="appendMarkerRoute(mark)">＋</button><button type="button" class="field-secondary" :aria-label="'Удалить ' + mark.label" :disabled="markerBusy || markerStorageBlocked" @click="deleteMarker(mark.id)">×</button></div>
            </li>
          </ul>
          <p v-else class="field-note">Метки не найдены.</p>
        </div>

        <div class="marker-transfer">
          <h3>Резервная копия меток</h3>
          <p class="field-note">Только личные метки текущего региона. Файл не отправляется на сервер и не содержит подложку карты.</p>
          <div class="layer-actions">
            <button type="button" :disabled="markerBusy || !personal.markers.length || markerStorageBlocked" @click="exportMarkers">Экспорт меток</button>
            <button type="button" :disabled="markerBusy || !!markerPendingImport || !!markerRetryFile" @click="markerFileInput?.click()">Импорт меток</button>
            <input ref="markerFileInput" type="file" accept=".json,application/json" hidden aria-label="Импорт личных меток JSON" @change="importMarkers" />
          </div>
          <div v-if="markerPendingImport || markerRetryFile" data-testid="marker-import-pending">
            <p v-if="markerPendingImport" class="field-note">Ожидают импорта: {{ markerPendingImport.markers.length }} меток. Они ещё не добавлены в сохранённый список.</p>
            <p v-else class="field-note">Импорт файла ещё не завершён, его можно повторить.</p>
            <div class="layer-actions">
              <button type="button" :disabled="markerBusy || markerStorageBlocked" @click="applyPendingMarkerImport">Повторить импорт меток</button>
              <button type="button" :disabled="markerBusy" @click="cancelPendingMarkerImport">Отменить импорт меток</button>
            </div>
          </div>
          <p class="field-note">Импорт добавляет новые метки, не удаляя существующие.</p>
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
        </div>
      </aside>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, onBeforeUnmount, ref, shallowRef, watch } from 'vue'
import * as L from 'leaflet'
import { LocateFixed,Share2,Maximize2,Minimize2,Search,Layers3,MousePointer2,Route as RouteIcon,Circle as CircleIcon,Copy,Info,X as XIcon,ChevronUp,ChevronDown } from 'lucide-vue-next'
import 'leaflet/dist/leaflet.css'
import { createQuickSearchLoader,findQuickSearchHits,findNearestQuickServices,isQuickSearchRegion,quickSearchHasAreas,quickSearchGroupLabel,quickSearchEntryDescription,mapBearingDegrees,type QuickSearchIndex,type QuickSearchHit } from '~/utils/map-quick-search'
import { findObjectMatches,rankObjectMatches } from '~/utils/map-object-search'
import { isSingleCoordinateLine, parseCoordinateInput } from '~/utils/map-coordinate-input'
import { parseSpawnAnchors, placeLabelRect, type PlaceAnchor, type ScreenRect } from '~/utils/map-place-labels'
import { ClusterTileShardCache, tileClusterKeys, tileWorldBounds, renderClusterTile } from '~/utils/cartographic-tiles'
import { parseVegetationManifest,parseVegetationShard,vegetationKeys,type VegetationManifest,type VegetationPoint } from '~/utils/map-vegetation'
import { parseClusterManifest, parseClusterSummary, parseClusterDetails, visibleClusterKeys, type ClusterKind, type ClusterManifest, type ClusterSummary, type ClusterDetails, type ClusterRegion } from '~/utils/map-clusters'
import { isSeasonalRegion, parseSeasonalPoints, isSeasonalBaselineRegion, parseSeasonalBaselineExamples, seasonalDateStatus, seasonalLayerId, seasonalBaselineLayerId, type SeasonalPoint } from '~/utils/map-seasonal-events'
import { parseReferenceManifest, parseReferencePoints, type ReferenceManifest, type ReferenceKind, type ReferencePoint } from '~/utils/map-references'
import {parseLootExtentManifest,visibleLootExtentKeys,parseLootExtentShard,type LootExtentManifest,type LootExtentFeature,type LootExtentShard} from '~/utils/map-loot-extents'
import {parseRasterRoadPilotV3,type RasterRoadPilot} from '~/utils/map-raster-road-pilot'
import {visibleRoadChainCount} from '~/utils/map-road-viewport'
import {parseWaterCells,type WaterCells} from '~/utils/map-water-cells'
import { parseBuildingBounds, type BuildingBounds } from '~/utils/map-building-bounds'
import { dayzTerrains } from '~/utils/dayz-version'
import { blankRoutes, parseRoutes, routeDistance, routeLegs, formatRouteLeg, routeDraftText, moveRoutePoint, maxRoutePoints, maxSavedRoutes, encodeRouteFile, decodeRouteFile, routeFileLimit, planRouteImport, mergeRouteImport, type RouteBackup, type SavedRoute, type RouteDraft, type RouteWorkspace } from '~/utils/map-routes'
import { blankMap, markerDistance, parsePersonalMap, type PersonalMarker, type PersonalMap } from '~/utils/native-map'
import { commitMapSnapshot } from '~/utils/map-storage-guard'
import { craftRecipeHref } from '~/utils/craft-links'
import { parseIngredientCeLookup, findExactIngredientCeItem } from '~/utils/craft-ingredient-links'
import { poiIcon, poiShape, validPoiColor } from '~/utils/map-poi'
import { createVectorViewportLoader, parseVectorRegion, type VectorRegion, type VectorPoint } from '~/utils/vector-shards'
import { ceUsageChoices, ceUsageMaskUrl } from '~/utils/map-usage'
import { overviewUrl, isOverviewRegion, categoriesCoveredByOverview, parseRegionalOverview, type RegionalOverview } from '~/utils/map-overview'
import { isPublicUsageLayer, type PublicUsageLayer, buildSharedViewUrl, parseSharedView, isTerrainId, isMapMode, isMapModeForTerrain, encodeMarkerFile, decodeMarkerFile, markerFileLimit, markerFileLimitMessage, chernarusCartographicLayers, chernarusNeutralCartographicLayers, normalizePublicMapLayers, type PublicMapLayer, type SharedMapView, type MapMode } from '~/utils/map-workspace'

const layerOverride=ref<PublicMapLayer[]|null>(null)
const layerOverrideReason=ref<'cartographic'|'shared'|null>(null)
const cartographyDismissed=ref(false)
function cartographyPreferenceKey(){return mapMode.value==='schematic'?'dayz-map-cartography-v1':'dayz-map-neutral-cartography-v1'}
function persistCartographicChoice(enabled:boolean) {
 if(layerOverrideReason.value!=='cartographic')return
 try{localStorage.setItem(cartographyPreferenceKey(),JSON.stringify({enabled,layers:layerOverride.value??[]}))}catch{/* optional */}
}
const overridden=(prefix:string)=>layerOverride.value?.filter(item=>item.startsWith(prefix)).map(item=>item.slice(prefix.length))??[]
function overrideGroup(prefix:string,ids:string[]) {
  if(layerOverride.value===null)return false
  layerOverride.value=normalizePublicMapLayers([...layerOverride.value.filter(item=>!item.startsWith(prefix)),...ids.map(id=>prefix+id)])
  persistCartographicChoice(true)
  return true
}
function overrideFlag(id:PublicMapLayer,value:boolean) {
  if(layerOverride.value===null)return false
  layerOverride.value=normalizePublicMapLayers([...layerOverride.value.filter(item=>item!==id),...(value?[id]:[])])
  persistCartographicChoice(true)
  return true
}
const terrainId = ref<(typeof dayzTerrains)[number]['id']>('chernarus')
const terrain = computed(() => dayzTerrains.find(item => item.id === terrainId.value) ?? dayzTerrains[0])
const personal = ref(blankMap())
const mapFrame=ref<HTMLDivElement|null>(null)
const workspaceFullscreenButton=ref<HTMLButtonElement|null>(null)
const workspaceFullscreenExit=ref<HTMLButtonElement|null>(null)
const canFullscreen = ref(false)
const fullscreen = ref(false)
const expandedMap = ref(false)
const immersive = computed(()=>fullscreen.value || expandedMap.value)
const schematicContext = ref(true)
const mapElement = ref<HTMLDivElement | null>(null)
const workspaceReady = ref(false)
const workspaceInitController = new AbortController()
const router = useRouter()
const markerLabel = ref('')
const editingMarker = ref<string | null>(null)
const markerDraftProtected = computed(() => !!editingMarker.value || !!markerLabel.value)
const markerBusy = ref(false)
const markerStorageStatus = ref<'ready' | 'conflict' | 'failure' | 'unverified' | 'unreadable'>('ready')
const markerStorageBlocked = computed(() => markerStorageStatus.value === 'conflict' || markerStorageStatus.value === 'unverified' || markerStorageStatus.value === 'unreadable')
const markerEditConflict = ref(false)
const markerDraftLocked = ref(false)
type PendingMarkerImport = {region: string; markers: {label:string; x:number; z:number}[]}
const markerPendingImport = ref<PendingMarkerImport | null>(null)
const markerRetryFile = shallowRef<File | null>(null)
let markerReadingFile: File | null = null
let markerLoadedRegion: string | null = null
type MarkerRecovery = {
  draft: {label:string; x:number | string; z:number | string; editId:string|null; original:PersonalMarker|null; editConflict:boolean} | null
  pending: PendingMarkerImport | null
  readingFile: File | null
}
const markerRecoveryByRegion = new Map<string,MarkerRecovery>()
let markerBaseRaw: string | null | undefined
let markerGeneration = 0
let markerEditOriginal: PersonalMarker | null = null
const routeWorkspace = ref(blankRoutes())
const routeBusy = ref(false)
const routeConflict = ref(false)
const routeRecoveryPending = ref(false)
const routeWriteState = ref<'idle'|'pending'|'failure'|'unverified'>('idle')
const routeVerificationMessage=ref('')
const routeWriteBlocked=computed(()=>routeConflict.value || routeRecoveryPending.value || routeWriteState.value==='unverified')
const routePersistedDraft = ref<string|undefined>(undefined)
type RouteSession = { region: string; key: string; size: number; raw: string|null|undefined; base: RouteWorkspace; tail: Promise<void>; revision:number; writingRaw?:string }
let routeSession: RouteSession | undefined
const routePendingRegions = new Map<string,{workspace:RouteWorkspace;raw:string|null|undefined;base:RouteWorkspace;recovery:boolean;imported:{region:string;routes:RouteBackup[]}|null}>()
let routeHydrating = false
const routeFileInput = ref<HTMLInputElement | null>(null)
const routeImport = ref<{region: string; routes: RouteBackup[]} | null>(null)
const routeTransferStatus = ref('')
let routeImportRequest = 0
const routeImportPlan = computed(() => routeImport.value?.region === terrainId.value ? planRouteImport(routeWorkspace.value.routes,routeImport.value.routes) : null)
const routeDraft = computed(() => routeWorkspace.value.draft)
const routeDraftIsPersisted = computed(()=>!routeWriteBlocked.value && routePersistedDraft.value===JSON.stringify(routeDraft.value))
const routeX = ref(0)
const routeZ = ref(0)
const routeEditIndex = ref<number | null>(null)
const draftDistance = computed(() => routeDistance(routeDraft.value.points))
const draftLegs = computed(() => routeLegs(routeDraft.value.points))
const draftText = computed(() => routeDraftText(terrain.value.label,routeDraft.value))
const routeCopyBusy = ref(false)
const routeCopyResult = ref<{text:string;message:string}|null>(null)
watch(draftText,()=>{routeCopyResult.value=null})

const routeDirty = computed(() => { const stored = routeWorkspace.value.routes.find(r => r.id === routeDraft.value.id); return stored ? JSON.stringify([stored.name, stored.points]) !== JSON.stringify([routeDraft.value.name, routeDraft.value.points]) : !!(routeDraft.value.name || routeDraft.value.points.length) })
const markerNameInput = ref<HTMLInputElement | null>(null)
const legacyMarkers = ref<PersonalMarker[]>([])
const markerX = ref<number | string>(0)
const markerZ = ref<number | string>(0)
const search = ref('')
const fromId = ref('')
const toId = ref('')
const notice = ref('')
const sharedUrl = ref('')
const panelElement = ref<HTMLElement | null>(null)
const panelScrollElement=ref<HTMLElement|null>(null)
const panelHeading=ref<HTMLElement|null>(null)
const objectSearchInput=ref<HTMLInputElement|null>(null)
const panelExpanded=ref(false)
let panelTrigger:HTMLElement|null=null
const markerFileInput = ref<HTMLInputElement | null>(null)
let initialView: SharedMapView | null = null
let pendingDetailZoom: number | null = null
const layerPresets = [
  { label: 'Основные', ids: ['water', 'medic', 'police', 'firefighter', 'contamination', 'fuel', 'landmark'] },
  { label: 'Лут', ids: ['water', 'water-infra', 'fuel', 'landmark', 'medic', 'police', 'military', 'firefighter', 'hunting', 'industrial', 'farm', 'town', 'village', 'coast', 'office', 'school', 'prison', 'underground', 'special', 'historical'] },
  { label: 'События', ids: ['vehicles', 'events', 'wreck', 'contamination', 'contamination-event', 'fresh', 'hop', 'travel'] },
  { label: 'Природа', ids: ['water', 'animal-predator', 'animal-game', 'animal-domestic', 'animal-ambient'] },
]
const mapMode = ref<MapMode>('cartographic')
const isVectorMap=computed(()=>mapMode.value==='schematic'||mapMode.value==='cartographic')
const reliefStatus = ref<'loading' | 'ready' | 'error'>('loading')
let reliefLayer: L.ImageOverlay | undefined
let fullReliefLayer: L.ImageOverlay | undefined
const fullReliefReady = ref(false)
type TileSpec = { region: string; layer: 'satellite' | 'relief'; worldSize: number; sourcePixels: number; sourceMetresPerPixel: number; minNativeZoom: number; maxNativeZoom: number; maxDisplayZoom: number; urlTemplate: string }
type TileManifest = { schema: string; tileSize: number; layers: TileSpec[] }
const tileManifest = shallowRef<TileManifest | null>(null)
const manifestStatus = ref<'idle' | 'loading' | 'ready' | 'error'>('idle')
const tileStatus = ref<'idle' | 'loading' | 'ready' | 'error'>('idle')
let tileLayer: L.TileLayer | undefined
let tileKey = ''
let tileManifestRequest: AbortController | undefined
let tileManifestTimer: number | undefined
const activeTileSpec = computed(() => tileManifest.value?.layers.find(spec => spec.region === terrainId.value && spec.layer === (mapMode.value === 'schematic' ? 'satellite' : mapMode.value)))
let syncingTiles = false
const mapZoom = ref(-12)
const detailStatus = ref<'idle' | 'loading' | 'ready' | 'error'>('idle')
let detailLayer: L.ImageOverlay | undefined
const activePixels = computed(() => {
  if (tileStatus.value === 'ready' && activeTileSpec.value) return activeTileSpec.value.sourcePixels
  return mapMode.value === 'relief' ? (fullReliefReady.value ? 4096 : 1024) : detailStatus.value === 'ready' ? terrain.value.basemapPixels : 2048
})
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
type MapPoint = { x: number; z: number; category: string; label: string; detail?: string; radius?: number; displayLabel?:string; eventGroup?:string }
type MapCategory = { id: string; label: string; color: string; count: number }
type MapData = { revision: string; points: MapPoint[]; categories: MapCategory[]; tierOverlay?: { url: string; legend: Array<{ label: string; color: string }> } }
const emptyData = (): MapData => ({ revision: '', points: [], categories: [] })
const data = shallowRef<MapData>(emptyData())
const dataStatus = ref<'loading' | 'ready' | 'error'>('loading')
const pointDataHash = ref('')
const fullDataReady = ref(false)
const fullLoading = ref(false)
const fullError = ref(false)
const vectorRegion = shallowRef<VectorRegion | null>(null)
const vectorMode = computed(() => !!vectorRegion.value && !fullDataReady.value)
const pointOverview = shallowRef<RegionalOverview|null>(null)
// The verified basic overview survives successful shard promotion within this
// same regional session. It is not a full point index or a compatibility hash.
let retainedOverview:RegionalOverview|null=null
const overviewMode = computed(()=>pointOverview.value?.region===terrainId.value && !fullDataReady.value)
let overviewPromotionId=-1
const viewportPoints = shallowRef<VectorPoint[]>([])
const viewportError = ref(false)
const viewportLoader = createVectorViewportLoader({ maxCachedCells: 80, concurrency: 4 })
const fullRegionCache = new Map<string, { data: MapData; hash: string }>()
let vectorManifestPromise: Promise<unknown> | undefined
let vectorManifestRequest: AbortController | undefined
let viewportRequest: AbortController | undefined
let viewportRequestId = 0
let viewportKey = ''
let fullPromise: Promise<boolean> | undefined
let fullPromiseId = -1
// A recipe lookup opens a new temporary regional view. Restoring its
// metadata must not overwrite the user's workspace/layer preferences.
let temporaryIngredientEntry = false
let ingredientCategoryEdited = false
let ingredientTierEdited = false
const invalidIngredientLink = ref(false)
const panelOpen = ref(true)
type PanelTab='search'|'layers'|'loot'|'markers'|'routes'|'info'
const panelTab=ref<PanelTab>('layers')
const panelTabs:{id:PanelTab;label:string}[]=[{id:'search',label:'Поиск'},{id:'layers',label:'Слои'},{id:'loot',label:'Лут'},{id:'markers',label:'Метки'},{id:'routes',label:'Маршруты'},{id:'info',label:'Справка'}]
const panelTitles:Record<PanelTab,string>={search:'Поиск и координаты',layers:'Слои карты',loot:'Лут Central Economy',markers:'Личные метки',routes:'Маршруты',info:'Справка и ссылки'}
const baseCategories=ref<string[]>([])
const enabledCategories=computed<string[]>({
 get:()=>layerOverride.value===null?baseCategories.value:overridden('poi:').filter(id=>data.value.categories.some(category=>category.id===id)),
 set:ids=>{if(!overrideGroup('poi:',ids)){ingredientCategoryEdited=true;baseCategories.value=ids}}
})
const baseTier=ref(false)
const tiersEnabled=computed({
 get:()=>layerOverride.value===null?baseTier.value:layerOverride.value.includes('tier')&&!!data.value.tierOverlay,
 set:value=>{if(!overrideFlag('tier',value)){ingredientTierEdited=true;baseTier.value=value}}
})
let tierLayer: L.ImageOverlay | undefined
const usagePreferenceKey = 'dayz-map-ce-usage-v1'
const baseUsage = ref<PublicUsageLayer | ''>('')
const usageSelection = computed<PublicUsageLayer | ''>({
  get: () => terrainId.value!=='chernarus' ? '' : layerOverride.value===null ? baseUsage.value : layerOverride.value.find(isPublicUsageLayer) ?? '',
  set: value => {
    if (terrainId.value!=='chernarus'||(value!==''&&!isPublicUsageLayer(value))) return
    if (!overrideGroup('usage:',value?[value.slice(6)]:[])) {
      baseUsage.value=value
      try { localStorage.setItem(usagePreferenceKey,value) } catch { /* optional preferences */ }
    }
  },
})
const usageStatus = ref<'idle'|'loading'|'ready'|'error'>('idle')
let usageLayer: L.ImageOverlay | undefined
function stopUsageMask() {
  const prior = usageLayer
  usageLayer = undefined
  const oldImage=prior?.getElement()
  prior?.off()
  prior?.remove()
  oldImage?.removeAttribute('src')
  usageStatus.value='idle'
}
function drawUsageMask() {
  stopUsageMask()
  const url=ceUsageMaskUrl(usageSelection.value)
  if (!map||!url||terrainId.value!=='chernarus') return
  const layer=L.imageOverlay(url,bounds(),{pane:'ceUsagePane',opacity:.61,interactive:false,alt:'Маска классификации CE',className:'ce-usage-mask'})
  usageLayer=layer
  usageStatus.value='loading'
  layer.on('load',()=>{if(usageLayer===layer)usageStatus.value='ready'})
  layer.on('error',()=>{if(usageLayer===layer)usageStatus.value='error'})
  layer.addTo(map)
  // At deep zoom show the native classification cells, never smooth/invent a contour.
  const image=layer.getElement()
  if(image)image.style.imageRendering='pixelated'
}
watch(usageSelection,drawUsageMask)
type ItemRecord = { id: string; category?: string; usages: string[]; values: string[]; nominal: number; min: number; tags: string[]; candidateCategories: string[] }
type ItemData = { revision: string; items: ItemRecord[] }
const emptyItemData = (): ItemData => ({ revision: '', items: [] })
const itemData = shallowRef<ItemData>(emptyItemData())
const itemStatus = ref<'idle' | 'loading' | 'ready' | 'error'>('idle')
const itemQuery = ref('')
const directIngredientClass = ref<string | null>(null)
const selectedItem = shallowRef<ItemRecord | null>(null)
const lootFilterActive = ref(false)
const itemResults = computed(() => {
  if (directIngredientClass.value !== null) {
    const exact = findExactIngredientCeItem(itemData.value, directIngredientClass.value)
    return exact ? [exact] : []
  }
  const q = itemQuery.value.toLocaleLowerCase('ru-RU')
  if (q.length < 2) return []
  const matches = itemData.value.items.filter(item => [item.id, item.category, ...item.usages, ...item.tags, ...item.values].some(value => value?.toLocaleLowerCase('ru-RU').includes(q)))
  const rank = (id: string) => id.toLocaleLowerCase('ru-RU') === q ? 0 : id.toLocaleLowerCase('ru-RU').startsWith(q) ? 1 : 2
  return matches.sort((a, b) => rank(a.id) - rank(b.id)).slice(0, 40)
})
const candidateCategoryNames = computed(() => data.value.categories.filter(category => selectedItem.value?.candidateCategories.includes(category.id)))
const canRefineItem = computed(() => !!selectedItem.value?.category && selectedItem.value.nominal > 0)
type ContainerRule = { categories: string[]; tags: string[]; usages: string[]; values: string[]; slots: number }
type PrototypeRule = { usages: string[]; values: string[]; containers: ContainerRule[] }
type CompatibilityData = { revision: string; pointCount: number; pointDataSha256: string; tierKeys: string[]; pointTiers: number[]; areaUsageKeys: string[]; pointAreaUsages: number[]; classes: Record<string, PrototypeRule> }
const compatibilityData = shallowRef<CompatibilityData | null>(null)
const compatibilityStatus = ref<'idle' | 'loading' | 'ready' | 'error'>('idle')
const refineLoot = ref(false)
const refinedLootActive = computed(() => refineLoot.value && compatibilityStatus.value === 'ready' && !!compatibilityData.value)
let compatibilityRequest: AbortController | undefined
let compatibilityRequestId = 0

const refinedCandidateIndexes = computed(() => {
  const result = new Set<number>()
  const compat = compatibilityData.value, item = selectedItem.value
  if (!refinedLootActive.value || !fullDataReady.value || !item || !compat || !item.category || item.nominal <= 0) return result
  const coincident = new Set<string>()
  const matches = (left: string[], right: string[]) => left.some(value => right.includes(value))
  for (const [index, point] of data.value.points.entries()) {
    const prototype = compat.classes[point.label]
    if (!prototype || !Array.isArray(prototype.containers) || !Array.isArray(prototype.usages) || !Array.isArray(prototype.values)) continue
    const tierBits = compat.pointTiers[index]
    const areaBits = compat.pointAreaUsages[index]
    const areaUsageMatch = item.usages.some(value => {
      const area = compat.areaUsageKeys.indexOf(value)
      return area >= 0 && (areaBits & (1 << area)) !== 0
    })
    const terrainTierMatch = item.values.some(value => {
      const tier = compat.tierKeys.indexOf(value)
      return tier >= 0 && (tierBits & (1 << tier)) !== 0
    })
    const ok = prototype.containers.some(container => {
      if (!(container.slots > 0) || !Array.isArray(container.categories) || !Array.isArray(container.tags) || !Array.isArray(container.usages) || !Array.isArray(container.values)) return false
      if (!container.categories.includes(item.category!)) return false
      if (item.tags.length && !matches(item.tags, container.tags)) return false
      if (item.usages.length && !areaUsageMatch && !matches(item.usages, prototype.usages) && !matches(item.usages, container.usages)) return false
      return !item.values.length || terrainTierMatch || matches(item.values, prototype.values) || matches(item.values, container.values)
    })
    if (!ok) continue
    const key = JSON.stringify([point.x, point.z, point.label])
    if (coincident.has(key)) continue
    coincident.add(key)
    result.add(index)
  }
  return result
})

const refinedCategories = computed(() => {
  const ids = new Set([...refinedCandidateIndexes.value].map(index => data.value.points[index]?.category))
  return data.value.categories.filter(category => ids.has(category.id))
})
async function loadCompatibility() {
  if (compatibilityStatus.value === 'ready' || compatibilityStatus.value === 'loading') return
  const region = terrainId.value, id = ++compatibilityRequestId
  compatibilityRequest?.abort()
  compatibilityRequest = new AbortController()
  compatibilityStatus.value = 'loading'
  try {
    if (!fullDataReady.value && !await ensureFullData()) throw new Error('Full point data unavailable')
    if (compatibilityRequestId !== id || terrainId.value !== region) return
    const hash = pointDataHash.value
    if (!hash || dataStatus.value !== 'ready') throw new Error('Unverified point data')
    const response = await fetch('/maps/data/' + region + '-compatibility.json', { signal: compatibilityRequest.signal })
    if (!response.ok) throw new Error('Failed to load compatibility')
    const result = await response.json() as CompatibilityData
    if (compatibilityRequestId !== id || terrainId.value !== region) return
    if (result.revision !== data.value.revision || result.revision !== itemData.value.revision ||
      result.pointDataSha256 !== hash || result.pointCount !== data.value.points.length ||
      !Array.isArray(result.pointTiers) || result.pointTiers.length !== result.pointCount ||
      !Array.isArray(result.tierKeys) || !result.tierKeys.length || result.tierKeys.length > 30 ||
      !result.pointTiers.every(value => Number.isInteger(value) && value >= 0 && value < (1 << result.tierKeys.length)) ||
      !Array.isArray(result.areaUsageKeys) || !result.areaUsageKeys.length || result.areaUsageKeys.length > 30 ||
      !Array.isArray(result.pointAreaUsages) || result.pointAreaUsages.length !== result.pointCount ||
      !result.pointAreaUsages.every(value => Number.isInteger(value) && value >= 0 && value < (1 << result.areaUsageKeys.length)) ||
      !result.classes || typeof result.classes !== 'object') throw new Error('Compatibility metadata mismatch')
    compatibilityData.value = result
    compatibilityStatus.value = 'ready'
  } catch {
    if (compatibilityRequestId === id) compatibilityStatus.value = 'error'
  }
}

function resetCompatibility() {
  compatibilityRequestId++
  compatibilityRequest?.abort()
  compatibilityData.value = null
  compatibilityStatus.value = 'idle'
  refineLoot.value = false
}
watch(refineLoot, enabled => { if (enabled) loadCompatibility() })
watch([refinedLootActive, refinedCandidateIndexes], () => { if (lootFilterActive.value) drawObjects() })

let itemRequest: AbortController | undefined
let itemRequestId = 0

async function loadItems() {
  if (itemStatus.value === 'ready' || itemStatus.value === 'loading') return
  const region = terrainId.value
  itemRequest?.abort()
  itemRequest = new AbortController()
  const id = ++itemRequestId
  itemStatus.value = 'loading'
  try {
    const response = await fetch('/maps/data/' + region + '-items.json', { signal: itemRequest.signal })
    if (!response.ok) throw new Error('Failed to load CE items')
    const result = await response.json() as ItemData
    if (!Array.isArray(result.items)) throw new Error('Invalid data')
    if (itemRequestId !== id || terrainId.value !== region) return
    itemData.value = result
    if (directIngredientClass.value !== null) {
      // Only select the exact class in the verified region. No automatic
      // Usage or Tier filter; a stale/incomplete table fails closed.
      const exact = findExactIngredientCeItem(result, directIngredientClass.value)
      if (exact) selectItem(exact)
    }
    itemStatus.value = 'ready'
  } catch {
    if (itemRequestId === id) itemStatus.value = 'error'
  }
}

function resetItems() {
  itemRequestId++
  itemRequest?.abort()
  resetCompatibility()
  itemStatus.value = 'idle'
  itemData.value = emptyItemData()
  selectedItem.value = null
  lootFilterActive.value = false
  itemQuery.value = ''
  directIngredientClass.value = null
}

function leaveExactIngredientLookup() {
  if (directIngredientClass.value === null) return
  directIngredientClass.value = null
  selectedItem.value = null
  lootFilterActive.value = false
  refineLoot.value = false
}

function selectItem(item: ItemRecord) {
  lootFilterActive.value = false
  refineLoot.value = false
  selectedItem.value = item
}
watch([panelTab, panelOpen], () => {
  if (panelTab.value === 'loot' && panelOpen.value) loadItems()
})
watch(lootFilterActive, drawObjects)

type NaturalLayerSpec = { id: string; label: string; url: string; color: string }
type NaturalManifest = { revision: string; regions: Record<string, NaturalLayerSpec[]> }
const naturalManifest = shallowRef<NaturalManifest | null>(null)
const naturalStatus = ref<'idle' | 'loading' | 'ready' | 'error'>('idle')
const naturalPreferences = ref<Record<string, string[]>>({})
const naturalFailures = ref<string[]>([])
const naturalLayers = new Map<string, L.ImageOverlay>()
let naturalRequest: AbortController | undefined
const availableNatural = computed(() => naturalManifest.value?.regions[terrainId.value] ?? [])
const enabledNatural = computed<string[]>({
  get: () => (layerOverride.value===null ? naturalPreferences.value[terrainId.value] ?? [] : overridden('natural:')).filter(id => availableNatural.value.some(layer => layer.id === id)),
  set: (ids) => {
    if(overrideGroup('natural:',ids))return
    naturalPreferences.value = { ...naturalPreferences.value, [terrainId.value]: ids.filter(id => availableNatural.value.some(layer => layer.id === id)) }
    try { localStorage.setItem('dayz-map-natural-v1', JSON.stringify(naturalPreferences.value)) } catch { /* optional preferences */ }
  },
})

async function loadNaturalManifest() {
  if (naturalStatus.value === 'ready' || naturalStatus.value === 'loading') return
  naturalRequest?.abort()
  const controller = new AbortController()
  naturalRequest = controller
  naturalStatus.value = 'loading'
  try {
    const response = await fetch('/maps/data/natural.json', { signal: controller.signal })
    if (!response.ok) throw new Error('Natural layer manifest unavailable')
    const manifest = await response.json() as NaturalManifest
    if (!manifest || typeof manifest.regions !== 'object' || !manifest.regions) throw new Error('Invalid natural mask manifest')
    const regions: Record<string, NaturalLayerSpec[]> = {}
    for (const terrain of dayzTerrains) {
      const entries = manifest.regions[terrain.id]
      if (!Array.isArray(entries)) continue
      regions[terrain.id] = entries.filter(entry => typeof entry?.id === 'string' && /^[a-z0-9-]+$/.test(entry.id) &&
        typeof entry.label === 'string' && /^#[0-9a-f]{6}$/i.test(entry.color) &&
        entry.url === '/maps/data/natural/' + terrain.id + '-' + entry.id + '.webp')
    }
    if (naturalRequest !== controller) return
    naturalManifest.value = { revision: manifest.revision, regions }
    naturalStatus.value = 'ready'
    drawNatural()
  } catch {
    if (naturalRequest === controller) naturalStatus.value = 'error'
  }
}

function restoreNaturalPreferences() {
  try {
    const saved = JSON.parse(localStorage.getItem('dayz-map-natural-v1') ?? 'null')
    if (!saved || typeof saved !== 'object') return
    for (const terrain of dayzTerrains) {
      if (Array.isArray(saved[terrain.id])) naturalPreferences.value[terrain.id] = saved[terrain.id].filter((value: unknown) => typeof value === 'string')
    }
  } catch { /* optional preferences */ }
}

let waterGeometry:WaterCells|undefined
let waterRequest:AbortController|undefined
let waterLayer:L.LayerGroup|undefined
let waterRenderer:L.Canvas|undefined
let neutralLandLayer:L.Rectangle|undefined
let waterDrawKey=''
const waterStatus=ref<'idle'|'loading'|'ready'|'error'>('idle')
function refreshWaterCells(){
 if(!map)return
 const use=mapMode.value==='cartographic'&&terrainId.value==='chernarus'
 if(use&&!neutralLandLayer)neutralLandLayer=L.rectangle(bounds(),{pane:'cartographicLandPane',stroke:false,fillColor:'#e4e3d8',fillOpacity:1,interactive:false}).addTo(map)
 if(!use){
  neutralLandLayer?.remove();neutralLandLayer=undefined
  waterLayer?.clearLayers();waterDrawKey='';waterRequest?.abort();waterRequest=undefined
  if(waterStatus.value==='loading')waterStatus.value='idle'
  return
 }
 const ids=enabledNatural.value.filter(id=>id==='sea'||id==='fresh-water')
 if(!ids.length){waterLayer?.clearLayers();waterDrawKey='';waterRequest?.abort();waterRequest=undefined;if(waterStatus.value==='loading')waterStatus.value='idle';return}
 if(!waterGeometry){
  if(waterStatus.value==='loading'||waterStatus.value==='error')return
  const req=new AbortController();waterRequest=req;waterStatus.value='loading'
  fetch('/maps/data/natural/chernarus-water-cells.geojson',{signal:req.signal}).then(response=>{
    if(!response.ok)throw new Error('Water geometry unavailable')
    return response.json()
  }).then(value=>{
    const geometry=parseWaterCells(value)
    if(waterRequest!==req||req.signal.aborted)return
    waterGeometry=geometry;waterStatus.value='ready';drawNatural()
  }).catch(()=>{if(waterRequest===req&&!req.signal.aborted){waterStatus.value='error';drawNatural()}})
  return
 }
 const key=[...ids].sort().join(',')
 if(key===waterDrawKey)return
 waterDrawKey=key;waterLayer?.clearLayers()
 if(!waterLayer||!waterRenderer)return
 for(const kind of ['sea','fresh'] as const){
  if(!ids.includes(kind==='sea'?'sea':'fresh-water'))continue
  const fill=kind==='sea'?'#adc8d2':'#82b2c4',stroke=kind==='sea'?'#89aeb9':'#7199ab'
  for(const polygon of waterGeometry[kind]){
   const rings=polygon.map(ring=>ring.map(([x,z])=>[z,x] as L.LatLngTuple))
   L.polygon(rings,{renderer:waterRenderer,pane:'cartographicWaterPane',color:stroke,weight:.55,opacity:.9,fillColor:fill,fillOpacity:1,fillRule:'evenodd',interactive:false}).addTo(waterLayer)
  }
 }
}
function redrawCartographicWater(){drawNatural()}
function retryWaterCells(){waterStatus.value='idle';waterDrawKey='';drawNatural()}
function drawNatural() {
  refreshWaterCells()
  const useVectorWater=mapMode.value==='cartographic'&&waterStatus.value==='ready'
  const desired = availableNatural.value.filter(layer => enabledNatural.value.includes(layer.id)&&!(useVectorWater&&['sea','fresh-water'].includes(layer.id)))
  const urls = new Set(desired.map(layer => layer.url))
  for (const [url, layer] of naturalLayers) {
    if (!urls.has(url)) {
      naturalLayers.delete(url)
      layer.remove()
    }
  }
  naturalFailures.value = naturalFailures.value.filter(url => urls.has(url))
  if (!map) return
  for(const layer of naturalLayers.values())layer.setOpacity(mapMode.value==='cartographic' ? .82 : .43)
  for (const spec of desired) {
    if (naturalLayers.has(spec.url) || naturalFailures.value.includes(spec.url)) continue
    const layer=L.imageOverlay(spec.url,bounds(),{pane:'naturalPane',opacity:mapMode.value==='cartographic' ? .82 : .43,interactive:false,alt:spec.label,className:'natural-mask-'+spec.id})
    naturalLayers.set(spec.url, layer)
    layer.on('error', () => {
      if (naturalLayers.get(spec.url) !== layer) return
      naturalLayers.delete(spec.url)
      layer.remove()
      naturalFailures.value = [...naturalFailures.value, spec.url]
    }).addTo(map)
  }
}
function retryNatural() { naturalFailures.value = []; drawNatural() }
watch([availableNatural, enabledNatural], drawNatural, { deep: true })


const buildingPreferences = ref<Record<string, boolean>>({})
const buildingEnabled = computed({
  get: () => layerOverride.value===null?!!buildingPreferences.value[terrainId.value]:layerOverride.value.includes('building-bounds'),
  set: (value: boolean) => {
    if(overrideFlag('building-bounds',value))return
    buildingPreferences.value = { ...buildingPreferences.value, [terrainId.value]: value }
    try { localStorage.setItem('dayz-map-building-bounds-v1', JSON.stringify(buildingPreferences.value)) } catch { /* optional preferences */ }
  }
})
const buildingStatus = ref<'idle'|'loading'|'ready'|'error'>('idle')
const buildingData = shallowRef<BuildingBounds[]>([])
const buildingVisible = ref(0)
let buildingRequest: AbortController | undefined
let buildingLayer: L.LayerGroup | undefined
let buildingRenderer: L.Canvas | undefined
const buildingCache = new Map<string,BuildingBounds[]>()
function restoreBuildingBounds() {
  try {
    const raw = JSON.parse(localStorage.getItem('dayz-map-building-bounds-v1') ?? '{}')
    for (const item of dayzTerrains) if (raw?.[item.id] === true) buildingPreferences.value[item.id] = true
  } catch { /* optional preferences */ }
}
function stopBuildingBounds() {
  const request = buildingRequest
  buildingRequest = undefined
  request?.abort()
  buildingLayer?.clearLayers()
  buildingVisible.value = 0
  buildingData.value = []
  buildingStatus.value = 'idle'
}
function retryBuildingBounds() { stopBuildingBounds(); refreshBuildingBounds() }
async function refreshBuildingBounds() {
  if (!map || !buildingEnabled.value || map.getZoom() < -1.25) {
    if (buildingStatus.value !== 'idle') stopBuildingBounds()
    return
  }
  if (buildingStatus.value === 'ready') { drawBuildingBounds(); return }
  if (buildingStatus.value !== 'idle') return
  const region = terrainId.value
  const cached = buildingCache.get(region)
  if (cached) { buildingData.value = cached; buildingStatus.value = 'ready'; drawBuildingBounds(); return }
  const request = new AbortController()
  buildingRequest = request
  buildingStatus.value = 'loading'
  try {
    const response = await fetch('/maps/data/building-bounds/' + region + '.geojson', { signal: request.signal })
    if (!response.ok) throw new Error('Historical bounds unavailable')
    const result = parseBuildingBounds(await response.json(), terrain.value.size)
    if (buildingRequest !== request || request.signal.aborted) return
    buildingCache.set(region, result)
    buildingData.value = result
    buildingStatus.value = 'ready'
    drawBuildingBounds()
  } catch {
    if (buildingRequest === request && !request.signal.aborted) buildingStatus.value = 'error'
  }
}
function drawBuildingBounds() {
  if (!map || !buildingLayer || !buildingRenderer) return
  buildingLayer.clearLayers()
  const bounds = map.getBounds()
  let count = 0
  for (const feature of buildingData.value) {
    const box = feature.box
    if (box.maxX < bounds.getWest() || box.minX > bounds.getEast() || box.maxZ < bounds.getSouth() || box.minZ > bounds.getNorth()) continue
    L.polygon(feature.ring.map(([x,z]) => [z,x] as L.LatLngTuple), { renderer: buildingRenderer, pane: 'buildingPane', color: mapMode.value==='cartographic'?'#566e86':'#f5cb6b', weight: 1.5, dashArray: '4 3', fillColor: mapMode.value==='cartographic'?'#566e86':'#f5cb6b', fillOpacity:.07, interactive: false }).addTo(buildingLayer)
    count++
  }
  buildingVisible.value = count
}
watch(buildingEnabled, refreshBuildingBounds)

type EstimatedMeta = { schema: string; region: string; sourceRevision: string; worldSizeM: number; pixels: number; supportedAreaFraction: number; strongAreaFraction: number; holdout: { p95AbsM: number } }
const estimatedStatus = ref<'idle'|'loading'|'ready'|'error'>('idle')
const estimatedMeta = shallowRef<EstimatedMeta | null>(null)
const estimatedPreferences = ref<Record<string, boolean>>({})
const estimatedEnabled = computed({
  get: () => terrainId.value !== 'livonia' && (layerOverride.value===null?!!estimatedPreferences.value[terrainId.value]:layerOverride.value.includes('estimated-y')),
  set: (value: boolean) => {
    if(overrideFlag('estimated-y',value))return
    estimatedPreferences.value = { ...estimatedPreferences.value, [terrainId.value]: value }
    try { localStorage.setItem('dayz-map-estimated-y-v1', JSON.stringify(estimatedPreferences.value)) } catch { /* optional preferences */ }
  }
})
const estimatedMetadataPath = computed(() => '/maps/estimated-relief/' + terrainId.value + '.json')
const percent = (fraction: number) => (fraction * 100).toLocaleString('ru-RU', { maximumFractionDigits: 1 }) + '%'
let estimatedRequest: AbortController | undefined
let estimatedLayer: L.ImageOverlay | undefined
function restoreEstimated() {
  try {
    const raw = JSON.parse(localStorage.getItem('dayz-map-estimated-y-v1') ?? '{}')
    for (const item of dayzTerrains) if (raw?.[item.id] === true) estimatedPreferences.value[item.id] = true
  } catch { /* optional preferences */ }
}
function stopEstimated() {
  estimatedRequest?.abort()
  estimatedRequest = undefined
  estimatedLayer?.remove()
  estimatedLayer = undefined
  estimatedMeta.value = null
  estimatedStatus.value = 'idle'
}
async function loadEstimated() {
  stopEstimated()
  if (!map || !estimatedEnabled.value || terrainId.value === 'livonia') return
  const region = terrainId.value
  const request = new AbortController()
  estimatedRequest = request
  estimatedStatus.value = 'loading'
  try {
    const response = await fetch('/maps/estimated-relief/' + region + '.json', { signal: request.signal })
    if (!response.ok) throw new Error('Estimated height metadata unavailable')
    const meta = await response.json() as EstimatedMeta
    const fraction = (value: number) => Number.isFinite(value) && value >= 0 && value <= 1
    if (meta.schema !== 'dayz-ce-estimated-object-y-v1' || meta.region !== region || meta.worldSizeM !== terrain.value.size ||
      meta.pixels !== 1024 || !/^[0-9a-f]{40}$/i.test(meta.sourceRevision) ||
      !fraction(meta.supportedAreaFraction) || !fraction(meta.strongAreaFraction) || meta.strongAreaFraction > meta.supportedAreaFraction ||
      !Number.isFinite(meta.holdout?.p95AbsM) || meta.holdout.p95AbsM < 0) throw new Error('Invalid height metadata')
    if (estimatedRequest !== request || request.signal.aborted || !map) return
    estimatedMeta.value = meta
    const layer = L.imageOverlay('/maps/estimated-relief/' + region + '.webp', bounds(), {
      pane: 'estimatedPane', opacity: .8, interactive: false, alt: 'Оценка высоты оснований отдельных игровых объектов CE'
    })
    estimatedLayer = layer
    layer.on('load', () => { if (estimatedLayer === layer) estimatedStatus.value = 'ready' })
      .on('error', () => { if (estimatedLayer === layer) { estimatedStatus.value = 'error'; layer.remove(); estimatedLayer = undefined } })
      .addTo(map)
  } catch {
    if (estimatedRequest === request && !request.signal.aborted) estimatedStatus.value = 'error'
  }
}
watch(estimatedEnabled, loadEstimated)

const clusterLegend: Array<{ id: ClusterKind; label: string; color: string }> = [
  { id: 'vegetation', label: 'Деревья и кустарники (группы)', color: '#78bc57' },
  { id: 'fruit', label: 'Плодовые деревья', color: '#ffcb65' },
  { id: 'path', label: 'Дорожные точки и фрагменты', color: '#ebd6ae' },
  { id: 'rail', label: 'Железнодорожные точки', color: '#e0b0ee' },
]
function clusterPalette(){
 return mapMode.value==='cartographic'?{vegetation:'#8da67f',fruit:'#6c8c42',path:'#9b794e',rail:'#685e78'}:Object.fromEntries(clusterLegend.map(entry=>[entry.id,entry.color]))
}
const clusterManifest = shallowRef<ClusterManifest | null>(null)
const clusterRegion = computed(() => clusterManifest.value?.regions[terrainId.value])
const clusterStatus = ref<'idle'|'loading'|'ready'|'error'>('idle')
const clusterViewStatus = ref<'idle'|'loading'|'ready'|'error'>('idle')
const clusterViewMode = ref<'summary'|'detail'|'tiles'>('summary')
const clusterPreferences = ref<Record<string, ClusterKind[]>>({})
const enabledClusters = computed<ClusterKind[]>({
  get: () => layerOverride.value===null?clusterPreferences.value[terrainId.value]??[]:overridden('ce:') as ClusterKind[],
  set: (ids) => {
    if(overrideGroup('ce:',ids))return
    clusterPreferences.value = { ...clusterPreferences.value, [terrainId.value]: ids.filter(id => clusterLegend.some(entry => entry.id === id)) }
    try { localStorage.setItem('dayz-map-clusters-v1', JSON.stringify(clusterPreferences.value)) } catch { /* optional preferences */ }
  }
})
function restoreClusters() {
  try {
    const raw = JSON.parse(localStorage.getItem('dayz-map-clusters-v1') ?? '{}')
    for (const item of dayzTerrains) {
      if (Array.isArray(raw?.[item.id])) clusterPreferences.value[item.id] = raw[item.id].filter((value: unknown) => clusterLegend.some(entry => entry.id === value))
    }
  } catch { /* optional preferences */ }
}
const baseExactVegetation=ref(false)
const exactVegetationEnabled=computed({
 get:()=>layerOverride.value===null?baseExactVegetation.value:layerOverride.value.includes('exact-vegetation'),
 set:value=>{if(!overrideFlag('exact-vegetation',value))baseExactVegetation.value=value}
})
const spawnAnchorData=shallowRef<PlaceAnchor[]>([])
const spawnAnchorStatus=ref<'idle'|'loading'|'ready'|'error'>('idle')
let spawnAnchorRequest:AbortController|undefined
async function loadSpawnAnchors(){
 if(terrainId.value!=='chernarus'||!spawnLabelsEnabled.value||spawnAnchorStatus.value==='loading'||spawnAnchorStatus.value==='ready')return
 const request=new AbortController();spawnAnchorRequest=request;spawnAnchorStatus.value='loading'
 try{
  const response=await fetch('/maps/data/chernarus-spawn-labels.json',{signal:request.signal})
  if(!response.ok)throw new Error('Spawn labels unavailable')
  const result=parseSpawnAnchors(await response.json(),'chernarus',15360)
  if(spawnAnchorRequest!==request||request.signal.aborted)return
  spawnAnchorData.value=result;spawnAnchorStatus.value='ready';drawObjects()
 }catch{if(spawnAnchorRequest===request&&!request.signal.aborted)spawnAnchorStatus.value='error'}
}
const baseRoadPilot=ref(false)
const rasterRoadPilotEnabled=computed({
 get:()=>terrainId.value==='chernarus'&&(layerOverride.value===null?baseRoadPilot.value:layerOverride.value.includes('roads:raster-pilot')),
 set:value=>{if(!overrideFlag('roads:raster-pilot',value)){baseRoadPilot.value=value;try{localStorage.setItem('dayz-map-road-pilot-v1',value?'true':'false')}catch{/* optional */}}}
})
const roadPilotAreas=[
 {id:'benchmark',label:'Солнечный',x:13436.25,z:6536.25},
 {id:'east-north',label:'Северо-восточное побережье',x:13263.75,z:10743.75},
 {id:'east-south',label:'Восточное побережье',x:13496.25,z:4818.75},
 {id:'southeast',label:'Юго-восточное побережье',x:12753.75,z:3648.75},
 {id:'south',label:'Южное побережье',x:4931.25,z:2268.75},
 {id:'southwest',label:'Юго-западное побережье',x:2808.75,z:2021.25},
 {id:'north',label:'Северная внутренняя дорога',x:6363.75,z:12708.75},
 {id:'west-edge',label:'Западный край побережья',x:581.25,z:1743.75},
 {id:'west-coast',label:'Западное побережье',x:1788.75,z:2201.25},
 {id:'west-inland',label:'Западная внутренняя дорога',x:2478.75,z:11988.75},
 {id:'south-bypass',label:'Южный городской обход',x:7548.75,z:3168.75},
 {id:'southeast-harbor',label:'Юго-восточный прибрежный участок',x:11748.75,z:3431.25},
 {id:'north-inland',label:'Северо-восточная внутренняя дорога',x:8628.75,z:12843.75},
 {id:'central-west',label:'Центральная часть',x:7511.25,z:7541.25},
 {id:'central-lower',label:'Центрально-южная часть',x:8561.25,z:6641.25}
] as const
const roadPilotArea=ref<string>('benchmark')
const roadPilotStatus=ref<'idle'|'loading'|'ready'|'error'>('idle')
const roadPilotTotal=ref(0)
const roadPilotVisible=ref<number|null>(null)
let roadPilotData:RasterRoadPilot|undefined
let roadPilotRequest:AbortController|undefined
let roadPilotLayer:L.LayerGroup|undefined
let roadPilotRenderer:L.Canvas|undefined
let roadPilotStyle=''
function stopRoadPilot(){
 roadPilotRequest?.abort();roadPilotRequest=undefined;roadPilotStyle='';roadPilotLayer?.clearLayers()
 roadPilotVisible.value=null
 if(roadPilotStatus.value==='loading')roadPilotStatus.value='idle'
}
function refreshRoadPilotViewport(){
 if(!map||terrainId.value!=='chernarus'||!isVectorMap.value||!rasterRoadPilotEnabled.value||!roadPilotData){roadPilotVisible.value=null;return}
 const size=map.getSize()
 if(size.x<=0||size.y<=0){roadPilotVisible.value=null;return}
 const view=map.getBounds()
 roadPilotVisible.value=visibleRoadChainCount(roadPilotData,{west:view.getWest(),south:view.getSouth(),east:view.getEast(),north:view.getNorth()})
}
function refreshRoadPilot(){
 if(!map||terrainId.value!=='chernarus'||!isVectorMap.value||!rasterRoadPilotEnabled.value){stopRoadPilot();return}
 if(!roadPilotData){
  if(roadPilotStatus.value==='loading'||roadPilotStatus.value==='error')return
  const req=new AbortController();roadPilotRequest=req;roadPilotStatus.value='loading'
  fetch('/maps/data/natural/chernarus-raster-road-pilot-v3.geojson',{signal:req.signal}).then(response=>{
   if(!response.ok)throw new Error('Raster road pilot unavailable')
   return response.json()
  }).then(value=>{
   const lines=parseRasterRoadPilotV3(value)
   if(roadPilotRequest!==req||req.signal.aborted)return
   roadPilotData=lines;roadPilotTotal.value=lines.length;roadPilotStatus.value='ready';refreshRoadPilot()
  }).catch(()=>{if(roadPilotRequest===req&&!req.signal.aborted)roadPilotStatus.value='error'})
  return
 }
 refreshRoadPilotViewport()
 const mode=mapMode.value
 if(roadPilotStyle===mode)return
 roadPilotStyle=mode;roadPilotLayer?.clearLayers()
 if(!roadPilotRenderer||!roadPilotLayer)return
 for(const line of roadPilotData){
  L.polyline(line.map(([x,z])=>[z,x] as L.LatLngTuple),{renderer:roadPilotRenderer,pane:'roadPilotPane',color:mode==='cartographic'?'#9c672c':'#f1bc72',weight:2,opacity:.9,dashArray:'7 3',interactive:false,lineCap:'butt',lineJoin:'round',smoothFactor:0}).addTo(roadPilotLayer)
 }
}
function retryRoadPilot(){roadPilotStatus.value='idle';roadPilotStyle='';refreshRoadPilot()}
function focusRoadPilot(){
 if(!map||terrainId.value!=='chernarus')return
 if(!isVectorMap.value)setMapMode('cartographic')
 coordinateSelected.value=false
 const area=roadPilotAreas.find(value=>value.id===roadPilotArea.value)??roadPilotAreas[0]
 map.setView([area.z,area.x],Math.max(-1,map.getZoom()),{animate:false})
 if(window.innerWidth<880){closePanel(false);nextTick(()=>mapElement.value?.focus({preventScroll:true}))}
}
watch(rasterRoadPilotEnabled,refreshRoadPilot)
const baseCeOrigins=ref(true)
const ceOriginsEnabled=computed({
 get:()=>terrainId.value==='chernarus'&&(layerOverride.value===null?baseCeOrigins.value:layerOverride.value.includes('origins:ce')),
 set:value=>{if(!overrideFlag('origins:ce',value))baseCeOrigins.value=value}
})
const baseLootExtents=ref(false)
const lootExtentsEnabled=computed({
 get:()=>terrainId.value==='chernarus'&&(layerOverride.value===null?baseLootExtents.value:layerOverride.value.includes('loot-extents')),
 set:value=>{if(!overrideFlag('loot-extents',value))baseLootExtents.value=value}
})
const lootExtentStatus=ref<'idle'|'loading'|'ready'|'error'>('idle')
const lootExtentVisible=ref(0)
let lootExtentManifest:LootExtentManifest|undefined
let lootExtentRequest:AbortController|undefined
let lootExtentViewKey=''
let lootExtentFeatures:LootExtentFeature[]=[]
const lootExtentCache=new Map<string,LootExtentShard>()
let lootExtentLayer:L.LayerGroup|undefined
let lootExtentRenderer:L.Canvas|undefined
function stopLootExtents(){
 lootExtentRequest?.abort();lootExtentRequest=undefined;lootExtentViewKey='';lootExtentFeatures=[]
 lootExtentLayer?.clearLayers();lootExtentVisible.value=0;lootExtentStatus.value='idle'
}
async function refreshLootExtents(){
 if(!map||terrainId.value!=='chernarus'||!isVectorMap.value||!lootExtentsEnabled.value||map.getZoom()<0){
  if(lootExtentStatus.value!=='idle')stopLootExtents();return
 }
 const box=clusterBox()
 if(!lootExtentManifest){
  if(lootExtentStatus.value==='loading'||lootExtentStatus.value==='error')return
  const req=new AbortController();lootExtentRequest=req;lootExtentStatus.value='loading'
  try{
   const response=await fetch('/maps/loot-extents/manifest.json',{signal:req.signal})
   if(!response.ok)throw new Error('Loot extents unavailable')
   const manifest=parseLootExtentManifest(await response.json())
   if(lootExtentRequest!==req||req.signal.aborted)return
   lootExtentManifest=manifest;lootExtentStatus.value='idle';refreshLootExtents()
  }catch{if(lootExtentRequest===req&&!req.signal.aborted)lootExtentStatus.value='error'}
  return
 }
 const manifest=lootExtentManifest
 const keys=visibleLootExtentKeys(manifest,box)
 const key=keys.join('|')
 if(key===lootExtentViewKey&&lootExtentStatus.value!=='idle'){if(lootExtentStatus.value==='ready')drawLootExtents();return}
 lootExtentRequest?.abort();lootExtentViewKey=key
 const req=new AbortController();lootExtentRequest=req;lootExtentStatus.value='loading'
 try{
  const result:LootExtentFeature[]=[]
  for(let i=0;i<keys.length;i+=4){
   if(req.signal.aborted)return
   const batch=await Promise.all(keys.slice(i,i+4).map(async cell=>{
    let shard=lootExtentCache.get(cell)
    if(shard){lootExtentCache.delete(cell);lootExtentCache.set(cell,shard);return shard}
    const response=await fetch(manifest.cells[cell].url,{signal:req.signal})
    if(!response.ok)throw new Error('Loot extent cell unavailable')
    shard=parseLootExtentShard(await response.json(),manifest,cell)
    if(!req.signal.aborted){lootExtentCache.set(cell,shard);while(lootExtentCache.size>16)lootExtentCache.delete(lootExtentCache.keys().next().value!)}
    return shard
   }))
   result.push(...batch.flatMap(shard=>shard.features))
  }
  if(lootExtentRequest!==req||req.signal.aborted||terrainId.value!=='chernarus')return
  lootExtentFeatures=result;lootExtentStatus.value='ready';drawLootExtents()
 }catch{if(lootExtentRequest===req&&!req.signal.aborted){lootExtentLayer?.clearLayers();lootExtentVisible.value=0;lootExtentStatus.value='error'}}
}
function retryLootExtents(){stopLootExtents();refreshLootExtents()}
function lootExtentPopup(feature:LootExtentFeature){
 const box=document.createElement('div')
 const title=document.createElement('strong');title.textContent=feature.className;box.append(title)
 const description=document.createElement('p');description.textContent='Область центров лута CE, не контур здания. Настроенных центров: '+feature.pointCount+' · X '+feature.x+' · Z '+feature.z;box.append(description)
 const height=document.createElement('p');height.textContent='Расчётный Y центров: '+feature.yMin.toFixed(1)+'–'+feature.yMax.toFixed(1)+' м. Не этажи и не гарантия появления лута.';box.append(height)
 return box
}
function drawLootExtents(){
 if(!map||!lootExtentLayer||!lootExtentRenderer)return
 lootExtentLayer.clearLayers()
 const box=clusterBox();let count=0
 for(const feature of lootExtentFeatures){
  const xs=feature.hull.map(p=>p[0]),zs=feature.hull.map(p=>p[1])
  if(Math.max(...xs)<box.minX||Math.min(...xs)>box.maxX||Math.max(...zs)<box.minZ||Math.min(...zs)>box.maxZ)continue
  if(count>=1200)break
  const polygon=L.polygon(feature.hull.map(([x,z])=>[z,x] as L.LatLngTuple),{renderer:lootExtentRenderer,pane:'lootExtentPane',color:mapMode.value==='cartographic'?'#80766a':'#d7c8b3',weight:1,dashArray:'2 2',fillColor:mapMode.value==='cartographic'?'#a29a8d':'#c6b6a1',fillOpacity:.22,interactive:tool.value==='select'})
  if(tool.value==='select')polygon.bindPopup(()=>lootExtentPopup(feature))
  polygon.addTo(lootExtentLayer);count++
 }
 lootExtentVisible.value=count
}
watch(lootExtentsEnabled,refreshLootExtents)
watch(ceOriginsEnabled,drawObjects)
const baseSpawnLabels=ref(false)
const spawnLabelsEnabled=computed({
 get:()=>layerOverride.value===null?baseSpawnLabels.value:layerOverride.value.includes('labels:spawn'),
 set:value=>{if(!overrideFlag('labels:spawn',value))baseSpawnLabels.value=value}
})
const exactVegetationZoom=computed(()=>isVectorMap.value && mapZoom.value>=(mapMode.value==='cartographic'?-2.5:-1.25))
const vegetationStatus=ref<'idle'|'loading'|'ready'|'error'>('idle')
const vegetationRegionCount=ref(0)
const activeClusterKinds=computed(()=>enabledClusters.value.filter(k=>!(k==='vegetation' && exactVegetationEnabled.value && exactVegetationZoom.value && vegetationStatus.value==='ready' && vegetationRegionCount.value>0)))
let vegetationManifest:VegetationManifest|undefined
let vegetationRequest:AbortController|undefined
let vegetationLayer:L.GridLayer|undefined
let vegetationCache:ClusterTileShardCache<VegetationPoint[]>|undefined
const vegetationTileRequests=new Map<HTMLCanvasElement,AbortController>()
function stopVegetation() {
  const previous=vegetationLayer;vegetationLayer=undefined
  vegetationRequest?.abort();vegetationRequest=undefined
  for(const controller of vegetationTileRequests.values())controller.abort()
  vegetationTileRequests.clear();vegetationCache?.clear();vegetationCache=undefined
  previous?.remove()
  vegetationStatus.value='idle';vegetationRegionCount.value=0
}
async function refreshVegetation() {
  if(!map || !exactVegetationEnabled.value || !exactVegetationZoom.value) {
    if(vegetationStatus.value!=='idle')stopVegetation()
    return
  }
  if(vegetationStatus.value!=='idle')return
  const region=terrainId.value,controller=new AbortController()
  vegetationRequest=controller;vegetationStatus.value='loading'
  try {
    if(!vegetationManifest) {
      const response=await fetch('/maps/vegetation/manifest.json',{signal:controller.signal})
      if(!response.ok)throw new Error('Vegetation manifest unavailable')
      vegetationManifest=parseVegetationManifest(await response.json(),dayzTerrains)
    }
    if(vegetationRequest!==controller||controller.signal.aborted||terrainId.value!==region)return
    const spec=vegetationManifest.regions[region],revision=vegetationManifest.revision
    vegetationRegionCount.value=spec?.count??0
    if(!spec?.count){vegetationStatus.value='ready';return}
    const cache=new ClusterTileShardCache<VegetationPoint[]>(async(key,signal)=>{
      const response=await fetch(spec.cells[key].url,{signal})
      if(!response.ok)throw new Error('Vegetation shard unavailable')
      return parseVegetationShard(await response.json(),revision,region,spec,key)
    },mapMode.value==='cartographic'?20:12,3)
    vegetationCache=cache
    const layer=L.gridLayer({pane:'vegetationPane',tileSize:256,noWrap:true,minZoom:mapMode.value==='cartographic'?-3:-2,maxZoom:2,bounds:bounds(),keepBuffer:1,updateWhenIdle:true})
    const dpr=Math.max(1,Math.min(window.devicePixelRatio || 1,3))
    layer.createTile=(coordinates:L.Coords,done:L.DoneCallback)=>{
      const canvas=document.createElement('canvas')
      canvas.className='vegetation-vector-tile'
      canvas.width=Math.round(256*dpr);canvas.height=Math.round(256*dpr)
      canvas.style.width='256px';canvas.style.height='256px';canvas.style.pointerEvents='none'
      const request=new AbortController();vegetationTileRequests.set(canvas,request)
      const box=tileWorldBounds(coordinates),halo=4/2**coordinates.z
      const keys=vegetationKeys(spec,{minX:box.minX-halo,maxX:box.maxX+halo,minZ:box.minZ-halo,maxZ:box.maxZ+halo})
      Promise.all(keys.map(key=>cache.get(key,request.signal))).then(shards=>{
        if(request.signal.aborted||vegetationLayer!==layer)return
        const ctx=canvas.getContext('2d')
        if(!ctx)throw new Error('Canvas unavailable')
        renderClusterTile(ctx,coordinates,[],['vegetation'],{worldSize:spec.worldSize,dpr:canvas.width/256,vegetationPoints:shards.flat(),vegetationRadius:mapMode.value==='cartographic'?(coordinates.z<=-2 ? .65 : .95):undefined,colors:mapMode.value==='cartographic'?{vegetation:'#91a886'}:undefined})
        done(undefined,canvas)
      }).catch(error=>{if(!request.signal.aborted&&vegetationLayer===layer)done(error instanceof Error?error:new Error('Vegetation tile error'),canvas)})
      .finally(()=>vegetationTileRequests.delete(canvas))
      return canvas
    }
    layer.on('tileunload',event=>{
      const canvas=event.tile as HTMLCanvasElement
      vegetationTileRequests.get(canvas)?.abort();vegetationTileRequests.delete(canvas)
    })
    layer.on('load',()=>{if(vegetationLayer===layer)vegetationStatus.value='ready'})
    layer.on('tileerror',()=>{queueMicrotask(()=>{if(vegetationLayer===layer){stopVegetation();vegetationStatus.value='error'}})})
    vegetationLayer=layer;layer.addTo(map)
  } catch {
    if(vegetationRequest===controller && !controller.signal.aborted)vegetationStatus.value='error'
  }
}
function retryVegetation(){stopVegetation();refreshVegetation()}
watch(exactVegetationEnabled,refreshVegetation)
watch(activeClusterKinds,()=>refreshClusters(),{deep:true})
let clusterManifestRequest: AbortController | undefined
let clusterViewRequest: AbortController | undefined
let clusterLayer: L.LayerGroup | undefined
let clusterRenderer: L.Canvas | undefined
let clusterKey = ''
let clusterSequence = 0
let clusterSummary: ClusterSummary | undefined
let clusterDetails: ClusterDetails[] = []
const summaryCache = new Map<string, ClusterSummary>()
const detailCache = new Map<string, ClusterDetails>()
let clusterTileLayer:L.GridLayer|undefined
let clusterTileCache:ClusterTileShardCache|undefined
let clusterTileRequests=new Map<HTMLCanvasElement,AbortController>()
const clusterTileFallback=ref(false)
let clusterTileFailedRegion=''
function stopClusterTiles() {
  const previous=clusterTileLayer
  clusterTileLayer=undefined
  for (const controller of clusterTileRequests.values()) controller.abort()
  clusterTileRequests.clear(); clusterTileCache?.clear(); clusterTileCache=undefined
  previous?.remove()
}
async function loadClusterShard(spec:ClusterRegion,region:string,revision:string,key:string,signal:AbortSignal) {
  const id=revision+':'+region+':'+key
  const cached=detailCache.get(id)
  if (cached) { detailCache.delete(id);detailCache.set(id,cached);return cached }
  const response=await fetch(spec.cells[key].url,{signal})
  if (!response.ok) throw new Error('Cluster cell unavailable')
  const [x,z]=key.split(':').map(Number)
  const result=parseClusterDetails(await response.json(),revision,region,spec.worldSize,x,z)
  if (!signal.aborted) {
    detailCache.set(id,result)
    while(detailCache.size>36)detailCache.delete(detailCache.keys().next().value!)
  }
  return result
}
function startClusterTiles(spec:ClusterRegion,region:string,revision:string,key:string) {
  if (!map || (clusterTileLayer && clusterKey===key)) return
  stopClusters()
  clusterKey=key;clusterViewMode.value='tiles';clusterViewStatus.value='loading'
  const cache= new ClusterTileShardCache((cell,signal)=>loadClusterShard(spec,region,revision,cell,signal),24,4)
  clusterTileCache=cache
  const kinds=[...activeClusterKinds.value]
  const colors=clusterPalette()
  const layer=L.gridLayer({pane:'clusterPane',tileSize:256,noWrap:true,minZoom:region==='chernarus'?-3:-2,maxZoom:2,
    bounds:bounds(),keepBuffer:1,updateWhenIdle:true})
  const dpr=Math.max(1,Math.min(window.devicePixelRatio || 1,3))
  layer.createTile=(coordinates: L.Coords, done: L.DoneCallback) => {
    const canvas=document.createElement('canvas')
    canvas.className='ce-vector-tile'
    canvas.width=Math.round(256*dpr);canvas.height=Math.round(256*dpr)
    canvas.style.width='256px';canvas.style.height='256px';canvas.style.pointerEvents='none'
    const controller=new AbortController()
    clusterTileRequests.set(canvas,controller)
    const keys=tileClusterKeys(spec,coordinates,256)
    Promise.all(keys.map(cell=>cache.get(cell,controller.signal))).then(shards=>{
      if(controller.signal.aborted || clusterTileLayer!==layer)return
      const ctx=canvas.getContext('2d')
      if(!ctx)throw new Error('Canvas unavailable')
      renderClusterTile(ctx,coordinates,shards,kinds,{worldSize:spec.worldSize,tileSize:256,dpr:canvas.width/256,colors,compactPoints:region==='chernarus'})
      done(undefined,canvas)
    }).catch(error=>{
      if(controller.signal.aborted||clusterTileLayer!==layer)return
      done(error instanceof Error?error:new Error('CE tile error'),canvas)
    }).finally(()=>clusterTileRequests.delete(canvas))
    return canvas
  }
  layer.on('loading',()=>{if(clusterTileLayer===layer)clusterViewStatus.value='loading'})
  layer.on('load',()=>{if(clusterTileLayer===layer)clusterViewStatus.value='ready'})
  layer.on('tileunload',event=>{
    const canvas=event.tile as HTMLCanvasElement
    clusterTileRequests.get(canvas)?.abort()
    clusterTileRequests.delete(canvas)
  })
  layer.on('tileerror',()=>{
    if(clusterTileLayer!==layer)return
    clusterTileFailedRegion=region;clusterTileFallback.value=true
    // Do not remove a GridLayer during Leaflet's own tile-error bookkeeping.
    queueMicrotask(()=>{if(clusterTileLayer===layer){stopClusters();refreshClusters()}})
  })
  clusterTileLayer=layer
  layer.addTo(map)
}
async function loadClusterManifest() {
  if (clusterStatus.value === 'ready' || clusterStatus.value === 'loading') return
  const request = new AbortController()
  clusterManifestRequest?.abort()
  clusterManifestRequest = request
  clusterStatus.value = 'loading'
  try {
    const response = await fetch('/maps/clusters/manifest.json', { signal: request.signal })
    if (!response.ok) throw new Error('Cluster manifest unavailable')
    const manifest = parseClusterManifest(await response.json(), dayzTerrains)
    if (clusterManifestRequest !== request) return
    clusterManifest.value = manifest
    clusterStatus.value = 'ready'
    refreshClusters()
  } catch {
    if (clusterManifestRequest === request && !request.signal.aborted) clusterStatus.value = 'error'
  }
}
function stopClusters() {
  stopClusterTiles()
  clusterSequence++
  clusterViewRequest?.abort()
  clusterViewRequest = undefined
  clusterKey = ''
  clusterSummary = undefined
  clusterDetails = []
  clusterLayer?.clearLayers()
  clusterViewStatus.value = 'idle'
}
function retryClusters() { clusterTileFailedRegion='';clusterTileFallback.value=false;stopClusters();refreshClusters() }
function clusterBox() {
  const view = map!.getBounds()
  return { minX: view.getWest(), maxX: view.getEast(), minZ: view.getSouth(), maxZ: view.getNorth() }
}
async function refreshClusters() {
  if (!map || !clusterManifest.value || !clusterRegion.value || !activeClusterKinds.value.length) {
    if (clusterKey) stopClusters()
    return
  }
  const region = terrainId.value, revision = clusterManifest.value.revision, spec = clusterRegion.value
  const box = clusterBox()
  const keys = visibleClusterKeys(spec, { minX: box.minX - 64, maxX: box.maxX + 64, minZ: box.minZ - 64, maxZ: box.maxZ + 64 })
  const detail = map.getZoom() >= -3.25 && keys.length <= 16
  if(detail && isVectorMap.value && map.getZoom()>=(region==='chernarus'?-2.75:-1.25) && clusterTileFailedRegion!==region) {
    const key=revision+':'+region+':tiles:'+mapMode.value+':'+activeClusterKinds.value.slice().sort().join(',')
    startClusterTiles(spec,region,revision,key)
    return
  }
  const nextKey = revision + ':' + region + ':' + (detail ? keys.join('|') : 'summary')
  if (clusterKey === nextKey) { drawClusters(); return }
  stopClusters()
  clusterKey = nextKey
  clusterViewMode.value = detail ? 'detail' : 'summary'
  const sequence = ++clusterSequence
  const request = new AbortController()
  clusterViewRequest = request
  clusterViewStatus.value = 'loading'
  const cacheKey = revision + ':' + region
  try {
    if (!detail) {
      let result = summaryCache.get(cacheKey)
      if (!result) {
        const response = await fetch(spec.summaryUrl, { signal: request.signal })
        if (!response.ok) throw new Error('Cluster summary unavailable')
        result = parseClusterSummary(await response.json(), revision, region, spec.worldSize)
        if (!request.signal.aborted) summaryCache.set(cacheKey, result)
      }
      if (sequence !== clusterSequence || request.signal.aborted) return
      clusterSummary = result
    } else {
      const results: ClusterDetails[] = []
      for (let i = 0; i < keys.length; i += 4) {
        if (request.signal.aborted) return
        const batch = await Promise.all(keys.slice(i, i + 4).map(async key => {
          const id = cacheKey + ':' + key
          let result = detailCache.get(id)
          if (result) { detailCache.delete(id); detailCache.set(id, result); return result }
          const response = await fetch(spec.cells[key].url, { signal: request.signal })
          if (!response.ok) throw new Error('Cluster cell unavailable')
          const [x,z] = key.split(':').map(Number)
          result = parseClusterDetails(await response.json(), revision, region, spec.worldSize, x, z)
          if (!request.signal.aborted) {
            detailCache.set(id, result)
            while (detailCache.size > 36) detailCache.delete(detailCache.keys().next().value!)
          }
          return result
        }))
        results.push(...batch)
      }
      if (sequence !== clusterSequence || request.signal.aborted) return
      clusterDetails = results
    }
    clusterViewStatus.value = 'ready'
    drawClusters()
  } catch {
    if (sequence === clusterSequence && !request.signal.aborted) {
      request.abort()
      clusterViewStatus.value = 'error'
    }
  }
}
function drawClusters() {
  if (!map || !clusterLayer || !clusterRenderer) return
  clusterLayer.clearLayers()
  const active = new Set(activeClusterKinds.value)
  const box = clusterBox()
  const visible = (x: number, z: number, size = 0) => x + size >= box.minX && x <= box.maxX && z + size >= box.minZ && z <= box.maxZ
  const colors=clusterPalette()
  function vegetation(x: number, z: number, size: number, count: number) {
    if (!count || !visible(x, z, size)) return
    L.rectangle([[z,x], [Math.min(z+size,terrain.value.size), Math.min(x+size,terrain.value.size)]], { renderer: clusterRenderer, pane: 'clusterPane', stroke: false, fillColor: colors.vegetation, fillOpacity: Math.min(.38, .08 + Math.log1p(count) / 22), interactive: false }).addTo(clusterLayer!)
  }
  function dot(x: number, z: number, kind: string, radius: number) {
    if (!visible(x,z)) return
    L.circleMarker([z,x], { renderer: clusterRenderer, pane: 'clusterPane', color: colors[kind], fillColor: colors[kind], weight: 1, fillOpacity: .8, opacity: .8, radius, interactive: false }).addTo(clusterLayer!)
  }
  if (clusterSummary) {
    const size = clusterSummary.gridSize
    for (const row of clusterSummary.cells) {
      if (!visible(row.x, row.z, size)) continue
      if (active.has('vegetation')) vegetation(row.x,row.z,size,row.vegetation)
      for (const kind of ['fruit','path','rail'] as const) {
        if (active.has(kind) && row[kind]) {
          const offsets = { fruit: [.33,.67], path: [.67,.33], rail: [.66,.66] }[kind]
          dot(Math.min(row.x+size*offsets[0], terrain.value.size), Math.min(row.z+size*offsets[1], terrain.value.size), kind, Math.min(7, 2+Math.log1p(row[kind])*.5))
        }
      }
    }
  }
  for (const shard of clusterDetails) {
    if (active.has('vegetation')) for (const row of shard.vegetation) vegetation(row.x,row.z,64,row.count)
    for (const point of shard.points) if (active.has(point.kind)) {
      if(point.sampleAxis) {
        const [from,to]=point.sampleAxis
        if(Math.max(from[0],to[0])<box.minX||Math.min(from[0],to[0])>box.maxX||Math.max(from[1],to[1])<box.minZ||Math.min(from[1],to[1])>box.maxZ)continue
        L.polyline([[from[1],from[0]],[to[1],to[0]]],{renderer:clusterRenderer,pane:'clusterPane',color:colors[point.kind],weight:map!.getZoom()<=-2 ? .9 : 1.3,dashArray:'2 2',opacity:.72,interactive:false}).addTo(clusterLayer!)
      } else if (point.footprint || point.straightFootprint) {
        const ring=point.footprint?.[0] ?? point.straightFootprint!
        const xs=ring.map(p=>p[0]), zs=ring.map(p=>p[1])
        if (Math.max(...xs)<box.minX || Math.min(...xs)>box.maxX || Math.max(...zs)<box.minZ || Math.min(...zs)>box.maxZ) continue
        L.polygon(ring.map(([x,z])=>[z,x]),{renderer:clusterRenderer,pane:'clusterPane',color:colors.path,weight:1,fillColor:colors.path,fillOpacity:.65,opacity:.85,interactive:false}).addTo(clusterLayer!)
      } else if (point.segment) {
        const [from, to] = point.segment
        if (Math.max(from[0],to[0]) < box.minX || Math.min(from[0],to[0]) > box.maxX ||
          Math.max(from[1],to[1]) < box.minZ || Math.min(from[1],to[1]) > box.maxZ) continue
        L.polyline([[from[1],from[0]], [to[1],to[0]]], { renderer: clusterRenderer, pane: 'clusterPane', color: colors.path, weight: 2, opacity: .8, interactive: false }).addTo(clusterLayer!)
      } else dot(point.x,point.z,point.kind,terrainId.value==='chernarus'?1.2:point.kind==='fruit'?3:2.5)
    }
  }
}
watch(enabledClusters, () => {
  if (!enabledClusters.value.length) stopClusters()
  else if (!clusterManifest.value) loadClusterManifest()
  else refreshClusters()
}, { deep: true })

const seasonalBaseline=computed(()=>isSeasonalBaselineRegion(terrainId.value))
const seasonalSupported=computed(()=>isSeasonalRegion(terrainId.value)||seasonalBaseline.value)
const seasonalSelectedLayerId=computed(()=>seasonalBaseline.value?seasonalBaselineLayerId:seasonalLayerId)
const seasonalPreferences=ref<Record<string,boolean>>({})
const seasonalBaselinePreferences=ref<Record<string,boolean>>({})
const seasonalEnabled=computed({
  get:()=>seasonalSupported.value&&(layerOverride.value===null?!!(seasonalBaseline.value?seasonalBaselinePreferences.value:seasonalPreferences.value)[terrainId.value]:layerOverride.value.includes(seasonalSelectedLayerId.value)),
  set:value=>{
    if(!seasonalSupported.value || overrideFlag(seasonalSelectedLayerId.value,value))return
    const preferences=seasonalBaseline.value?seasonalBaselinePreferences:seasonalPreferences
    preferences.value={...preferences.value,[terrainId.value]:value}
    try{localStorage.setItem(seasonalBaseline.value?'dayz-map-christmas-2026-baseline-v1':'dayz-map-christmas-2026-v1',JSON.stringify(preferences.value))}catch{/* optional */}
  },
})
const seasonalClock=ref(new Date())
const seasonalArchive=computed(()=>seasonalDateStatus(seasonalClock.value)==='archive')
let seasonalClockTimer:number|undefined
const seasonalStatus=ref<'idle'|'loading'|'ready'|'error'>('idle')
const seasonalPoints=shallowRef<SeasonalPoint[]>([])
let seasonalRequest:AbortController|undefined
let seasonalDataset:unknown
let seasonalBaselineDataset:unknown
let seasonalLayer:L.LayerGroup|undefined
function restoreSeasonalPreferences(){
  try{
    const raw=JSON.parse(localStorage.getItem('dayz-map-christmas-2026-v1')??'{}')
    for(const region of ['sakhal','nasdara'])if(raw?.[region]===true)seasonalPreferences.value[region]=true
  }catch{/* optional preferences */}
  try{
    const raw=JSON.parse(localStorage.getItem('dayz-map-christmas-2026-baseline-v1')??'{}')
    for(const region of ['chernarus','livonia'])if(raw?.[region]===true)seasonalBaselinePreferences.value[region]=true
  }catch{/* optional preferences */}
}
function stopSeasonal(){
  seasonalRequest?.abort();seasonalRequest=undefined
  seasonalPoints.value=[];seasonalStatus.value='idle';seasonalLayer?.clearLayers()
}
async function loadSeasonal(){
  stopSeasonal()
  const region=terrainId.value
  if(!map || (!isSeasonalRegion(region)&&!isSeasonalBaselineRegion(region)) || !seasonalEnabled.value)return
  const baseline=isSeasonalBaselineRegion(region)
  const controller=new AbortController();seasonalRequest=controller;seasonalStatus.value='loading'
  try{
    let raw=baseline?seasonalBaselineDataset:seasonalDataset
    if(!raw){
      const response=await fetch(baseline?'/maps/data/seasonal-christmas-2026-baseline.json':'/maps/data/seasonal-christmas-2026.json',{signal:controller.signal})
      if(!response.ok)throw new Error('Seasonal data unavailable')
      raw=await response.json()
    }
    const points=isSeasonalBaselineRegion(region)?parseSeasonalBaselineExamples(raw,region):parseSeasonalPoints(raw,region)
    if(seasonalRequest!==controller||controller.signal.aborted||terrainId.value!==region||!seasonalEnabled.value)return
    if(baseline)seasonalBaselineDataset=raw;else seasonalDataset=raw
    seasonalPoints.value=points;seasonalStatus.value='ready';drawSeasonal()
  }catch{
    if(seasonalRequest===controller&&!controller.signal.aborted&&terrainId.value===region&&seasonalEnabled.value){if(baseline)seasonalBaselineDataset=undefined;else seasonalDataset=undefined;seasonalStatus.value='error'}
  }
}
function seasonalLabel(point:SeasonalPoint){return seasonalBaseline.value?(point.kind==='tree'?'Пример ёлки · стандартная миссия CE':'Пример саней · стандартная миссия CE'):(point.kind==='tree'?'Возможная позиция ёлки':'Возможное место крушения саней')}
function seasonalPopup(point:SeasonalPoint){
  const box=document.createElement('div'),title=document.createElement('strong'),detail=document.createElement('p')
  title.textContent=(seasonalArchive.value?'Архив · ':'')+seasonalLabel(point)
  detail.textContent=(seasonalBaseline.value?'Базовый пример CE, ADPL-SA. Не сезонный файл координат. Совпадение с данными местности и позициями на сервере не подтверждено. ':'Рождество 2026 · CE, ADPL-SA. ' )+'Период 14.12.2026–11.01.2027 по объявлению. Не подтверждает наличие события или лута. X '+point.x+' · Z '+point.z
  box.append(title,detail);return box
}
function drawSeasonal(){
  if(!map||!seasonalLayer)return
  seasonalLayer.clearLayers()
  if(!seasonalEnabled.value||seasonalStatus.value!=='ready')return
  const view=map.getBounds(),interactive=tool.value==='select'
  for(const point of seasonalPoints.value){
    if(!view.contains([point.z,point.x]))continue
    const tree=point.kind==='tree'
    const label=seasonalLabel(point)
    const icon=L.divIcon({html:tree?'🎄':'🛷',className:'seasonal-map-icon '+(tree?'seasonal-tree-icon':'seasonal-sleigh-icon')+(seasonalBaseline.value?' seasonal-baseline-icon':''),iconSize:[24,24],iconAnchor:[12,12],popupAnchor:[0,-12]})
    L.marker([point.z,point.x],{pane:'seasonalPane',icon,title:label,alt:label,interactive,keyboard:interactive}).bindPopup(()=>seasonalPopup(point)).addTo(seasonalLayer)
  }
}
watch([terrainId,seasonalEnabled],loadSeasonal,{flush:'post'})

const referenceLegend: {id:ReferenceKind;label:string;color:string}[] = [
  {id:'reference',label:'Ориентиры разработчиков (не центры городов)',color:'#9de3d5'},
  {id:'underground',label:'Центры внешних триггеров (не входы/маршруты)',color:'#d8a8e7'},
]
const baseReferences=ref<ReferenceKind[]>([])
const enabledReferences=computed<ReferenceKind[]>({
 get:()=>layerOverride.value===null?baseReferences.value:overridden('ref:') as ReferenceKind[],
 set:ids=>{if(!overrideGroup('ref:',ids))baseReferences.value=ids}
})
const referenceStatus=ref<'idle'|'loading'|'ready'|'error'>('idle')
const referencePoints=shallowRef<ReferencePoint[]>([])
const referenceQuery=ref('')
const referenceResults=computed(()=>referenceQuery.value.length<2?[]:referencePoints.value.filter(p=>p.label.toLocaleLowerCase('ru-RU').includes(referenceQuery.value.toLocaleLowerCase('ru-RU'))).slice(0,40))
let referenceManifest:ReferenceManifest|undefined
let referenceRequest:AbortController|undefined
const referenceCache=new Map<string,ReferencePoint[]>()
let referenceLayer:L.LayerGroup|undefined
let contextLabelLayer:L.LayerGroup|undefined
let ceOriginLayer:L.LayerGroup|undefined
let ceOriginRenderer:L.Canvas|undefined
let referenceRenderer:L.Canvas|undefined
function stopReferences() {
  referenceRequest?.abort(); referenceRequest=undefined
  referencePoints.value=[]; referenceStatus.value='idle'
  referenceLayer?.clearLayers()
  drawObjects()
}
async function loadReferences() {
  stopReferences()
  if (!map || !enabledReferences.value.length) return
  const region=terrainId.value,size=terrain.value.size,kinds=[...enabledReferences.value],controller=new AbortController()
  referenceRequest=controller; referenceStatus.value='loading'
  try {
    if (!referenceManifest) {
      const response=await fetch('/maps/references/manifest.json',{signal:controller.signal})
      if (!response.ok) throw new Error('Reference manifest unavailable')
      referenceManifest=parseReferenceManifest(await response.json(),dayzTerrains.map(t=>t.id))
    }
    const jobs=kinds.map(async kind=>{
      const key=region+':'+kind, cached=referenceCache.get(key)
      if (cached) return cached
      const path=referenceManifest?.regions[region]?.[kind]
      if (!path) return []
      const response=await fetch(path,{signal:controller.signal})
      if (!response.ok) throw new Error('Reference layer unavailable')
      const points=parseReferencePoints(await response.json(),region,kind,size)
      referenceCache.set(key,points)
      return points
    })
    const points=(await Promise.all(jobs)).flat()
    if (referenceRequest!==controller || controller.signal.aborted || terrainId.value!==region) return
    referencePoints.value=points; referenceStatus.value='ready'; drawReferences();drawObjects()
  } catch {
    if (referenceRequest===controller && !controller.signal.aborted) referenceStatus.value='error'
  }
}
function referencePopup(point:ReferencePoint) {
  const box=document.createElement('div')
  const title=document.createElement('strong');title.textContent=point.label;box.append(title)
  const detail=document.createElement('p');detail.textContent=(point.kind==='reference'?'Ориентир разработчиков (DPL). Не центр города.':'Центр подземного триггера (ADPL-SA). Не вход и не гарантия доступа.')+' X '+point.x+' · Z '+point.z+' · Y '+point.y;box.append(detail)
  return box
}
function drawReferences() {
  if (!map || !referenceLayer || !referenceRenderer) return
  referenceLayer.clearLayers()
  const view=map.getBounds()
  for (const point of referencePoints.value.filter(p=>view.contains([p.z,p.x])).slice(0,1000)) {
    const color=referenceLegend.find(entry=>entry.id===point.kind)!.color
    const marker=L.circleMarker([point.z,point.x],{renderer:referenceRenderer,pane:'referencePane',radius:6,color,weight:2,fillColor:'#242d24',fillOpacity:.9,interactive:tool.value==='select',bubblingMouseEvents:false})
    marker.bindPopup(()=>referencePopup(point)).on('click',()=>setCoordinates(point.x,point.z)).addTo(referenceLayer)
  }
}
function focusReference(point:ReferencePoint) {
  if (!map) return
  map.setView([point.z,point.x],isVectorMap.value?0:satelliteMaxZoom.value,{animate:false})
  setCoordinates(point.x,point.z)
  L.popup().setLatLng([point.z,point.x]).setContent(referencePopup(point)).openOn(map)
  if(window.innerWidth<880){closePanel(false);nextTick(()=>mapElement.value?.focus({preventScroll:true}))}
}
watch(enabledReferences,loadReferences,{deep:true})
const objectQuery = ref('')
const searchScope=ref<'quick'|'full'>('quick')
const quickSearchActive=computed(()=>isQuickSearchRegion(terrainId.value)&&searchScope.value==='quick')
function searchAllObjects(){
 searchScope.value='full'
 nextTick(()=>objectSearchInput.value?.focus({preventScroll:true}))
}
const quickIndex=shallowRef<QuickSearchIndex|null>(null)
const quickStatus=ref<'idle'|'loading'|'ready'|'error'>('idle')
const quickLoader=createQuickSearchLoader()
let quickEpoch=0
function resetQuickSearch(){
 quickEpoch++;quickLoader.reset();quickIndex.value=null;quickStatus.value='idle';searchScope.value='quick'
}
async function loadQuickSearch(){
 if(!quickSearchActive.value||quickStatus.value==='loading'||quickStatus.value==='ready')return
 const id=++quickEpoch,region=terrainId.value
 quickStatus.value='loading'
 try{
  const result=await quickLoader.load(region)
  if(id!==quickEpoch||terrainId.value!==region)return
  if(!result){quickStatus.value='idle';return}
  quickIndex.value=result;quickStatus.value='ready'
 }catch{if(id===quickEpoch&&terrainId.value===region)quickStatus.value='error'}
}
const quickGroups=computed(()=>quickSearchActive.value&&quickIndex.value&&quickIndex.value.region===terrainId.value?findQuickSearchHits(quickIndex.value,objectQuery.value,centerCoordinates.value):[])

const layerQuery=ref('')
const filteredLayerCategories=computed(()=>{const q=layerQuery.value.toLocaleLowerCase('ru-RU');return data.value.categories.filter(category=>!q||category.label.toLocaleLowerCase('ru-RU').includes(q)||category.id.includes(q))})
const visibleCount = ref(0)
const renderedCount = ref(0)
const clusterCount = ref(0)
const clipped = ref(false)
const categoryById = computed(() => new Map(data.value.categories.map(category => [category.id, category])))
const activeLegend = computed(() => {
  const ids = new Set(lootFilterActive.value && selectedItem.value
    ? refinedLootActive.value ? refinedCategories.value.map(category => category.id) : selectedItem.value.candidateCategories
    : enabledCategories.value)
  return data.value.categories.filter(category => ids.has(category.id))
})
// All categories retain their global metadata/counts. Only the regional basic
// categories are fully represented in the overview point array.
const overviewCoverageComplete=computed(()=>categoriesCoveredByOverview(activeLegend.value.map(category=>category.id),terrainId.value))
const overviewNeedsMore=computed(()=>overviewMode.value&&(!overviewCoverageComplete.value||mapZoom.value>=-3))
const objectMatches = computed(() => fullDataReady.value&&!quickSearchActive.value
  ? findObjectMatches(data.value.points, objectQuery.value, new Map(data.value.categories.map(category=>[category.id,category.label]))) : [])
const objectResults = computed(() => rankObjectMatches(objectMatches.value, centerCoordinates.value))
const coordinateInput = ref('')
const coordinateError = ref('')
const displayCoordinates=ref({x:0,z:0})
const centerCoordinates=ref({x:0,z:0})
const coordinateSelected=ref(false)
const displayedMapCoordinates=computed(()=>coordinateSelected.value?displayCoordinates.value:centerCoordinates.value)
const viewMetresPerPixel=computed(()=>Math.pow(2,-mapZoom.value).toLocaleString('ru-RU',{maximumFractionDigits:2}))
const activeLayerCount=computed(()=>collectPublicLayers().length)
const tool = ref<'select' | 'route' | 'circle'>('select')
const circlePoints = ref<L.LatLng[]>([])
const measurePoints = computed(() => tool.value === 'route' ? routeDraft.value.points.map(p => L.latLng(p.z,p.x)) : circlePoints.value)
const measureTotal = computed(() => measurePoints.value.slice(1).reduce((sum, point, index) => sum + Math.hypot(point.lng - measurePoints.value[index].lng, point.lat - measurePoints.value[index].lat), 0))
let objectsLayer: L.LayerGroup | undefined
let selectionLayer: L.LayerGroup | undefined
let measureLayer: L.LayerGroup | undefined
let objectsRenderer: L.Canvas | undefined
let objectDrawFrame: number | undefined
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

async function copyRouteDraftText() {
  if (routeCopyBusy.value || !routeDraft.value.points.length) return
  const text = draftText.value
  routeCopyBusy.value=true
  routeCopyResult.value=null
  try {
    await navigator.clipboard.writeText(text)
    if (draftText.value===text) routeCopyResult.value={text,message:'Текст черновика скопирован.'}
  } catch {
    if (draftText.value===text) routeCopyResult.value={text,message:'Копирование недоступно. Выделите текст выше и скопируйте вручную.'}
  } finally { routeCopyBusy.value=false }
}

function applyPreset(ids: string[]) {
  enabledCategories.value = data.value.categories.filter(category => ids.includes(category.id) && category.count > 0).map(category => category.id)
}
function enableSparse() { applyPreset(layerPresets[0].ids) }

function switchPanelTab(tab:PanelTab){
  panelTab.value=tab
  nextTick(()=>{if(panelScrollElement.value)panelScrollElement.value.scrollTop=0})
}
function openPanel(tab:PanelTab,trigger?:HTMLElement|null){
  if(trigger)panelTrigger=trigger
  else if(document.activeElement instanceof HTMLElement&&!panelElement.value?.contains(document.activeElement))panelTrigger=document.activeElement
  switchPanelTab(tab);panelOpen.value=true
  nextTick(()=>{if(tab==='search'&&objectSearchInput.value)objectSearchInput.value.focus({preventScroll:true});else panelHeading.value?.focus({preventScroll:true})})
}
function closePanel(returnFocus=true){
  panelOpen.value=false;panelExpanded.value=false
  if(returnFocus)nextTick(()=>{if(panelTrigger?.isConnected&&panelTrigger.getClientRects().length)panelTrigger.focus({preventScroll:true});else mapElement.value?.focus({preventScroll:true})})
}
function togglePanelFor(tab:PanelTab,event:Event){
  if(panelOpen.value&&panelTab.value===tab)closePanel()
  else openPanel(tab,event.currentTarget as HTMLElement)
}
function useCurrentCenter(){coordinateInput.value=centerCoordinates.value.x+' '+centerCoordinates.value.z;coordinateError.value=''}

function persistWorkspace() {
  if(layerOverrideReason.value==='shared')return
  try { localStorage.setItem('dayz-map-workspace-v1', JSON.stringify({ region: terrainId.value, mode: mapMode.value })) } catch { /* optional preferences */ }
}

function restoreWorkspace() {
  const params = new URL(router.currentRoute.value.fullPath, window.location.origin).searchParams
  initialView = parseSharedView(params)
  const ingredient = parseIngredientCeLookup(params)
  invalidIngredientLink.value = params.has('ingredient') && ingredient === null
  temporaryIngredientEntry = params.has('ingredient')
  try {
    const saved = JSON.parse(localStorage.getItem('dayz-map-workspace-v1') ?? 'null')
    if (isTerrainId(saved?.region)) terrainId.value = saved.region
    if (isMapMode(saved?.mode)) mapMode.value = saved.mode
  } catch { /* optional preferences */ }
  if (initialView) {
    if(initialView.layers!==undefined){layerOverride.value=[...initialView.layers];layerOverrideReason.value='shared'}
    terrainId.value = initialView.region
    mapMode.value = initialView.mode
  }
  if (ingredient) {
    terrainId.value = ingredient.region
    directIngredientClass.value = ingredient.className
    itemQuery.value = ingredient.className
  }
  if (!isMapModeForTerrain(mapMode.value,terrainId.value)) mapMode.value = mapMode.value==='cartographic'?'schematic':'satellite'
}

function restoreSharedView() {
  const view = initialView
  initialView = null
  if (!view || !map) return
  const zoom = Math.min(view.zoom, map.getMaxZoom())
  if (!isVectorMap.value && view.zoom > zoom) pendingDetailZoom = view.zoom
  map.setView([view.z, view.x], zoom, { animate: false })
  setCoordinates(view.x, view.z)
}

function applyCartographicPreset(remember=true) {
 if(terrainId.value!=='chernarus')return
 if(!isVectorMap.value)setMapMode('cartographic')
 layerOverride.value=normalizePublicMapLayers([...(mapMode.value==='schematic'?chernarusCartographicLayers:chernarusNeutralCartographicLayers),'poi:fuel'])
 layerOverrideReason.value='cartographic'
 cartographyDismissed.value=false
 if(remember)persistCartographicChoice(true)
}
function clearLayerOverride(dismiss=true) {
 if(dismiss){cartographyDismissed.value=true;persistCartographicChoice(false)}
 layerOverride.value=null;layerOverrideReason.value=null
}
// Leaving a shared example is not dismissal of the reader's own preset.
// Restore the same mode's preferences without writing new defaults just
// because a link was opened. Explicit preset dismissal remains unchanged.
function returnToMyLayers() {
 if(layerOverrideReason.value!=='shared'){clearLayerOverride(true);return}
 clearLayerOverride(false)
 cartographyDismissed.value=false
 maybeCartographicDefault(false)
}
function maybeCartographicDefault(remember=true) {
 if(terrainId.value!=='chernarus'||!isVectorMap.value||layerOverride.value!==null||cartographyDismissed.value)return
 try{
  const saved=JSON.parse(localStorage.getItem(cartographyPreferenceKey())??'null')
  if(saved?.enabled===false)return
  if(saved?.enabled===true&&Array.isArray(saved.layers)){
   layerOverride.value=normalizePublicMapLayers(saved.layers);layerOverrideReason.value='cartographic';return
  }
 }catch{/* optional preferences */}
 if(mapMode.value==='cartographic'){applyCartographicPreset(remember);return}
 if(clusterPreferences.value.chernarus!==undefined)return
 // Existing users with customized layer choices retain them. The old
 // default sparse categories are safe to enrich in a temporary preset.
 try{
  const saved=JSON.parse(localStorage.getItem('dayz-map-layers:chernarus')??'null')
  if(Array.isArray(saved)&&JSON.stringify([...saved].sort())!==JSON.stringify([...layerPresets[0].ids].sort()))return
 }catch{/* optional preferences */}
 applyCartographicPreset(remember)
 if(naturalPreferences.value.chernarus!==undefined){
  if(remember)overrideGroup('natural:',naturalPreferences.value.chernarus)
  else layerOverride.value=normalizePublicMapLayers([...(layerOverride.value??[]).filter(id=>!id.startsWith('natural:')),...naturalPreferences.value.chernarus.map(id=>'natural:'+id)])
 }
}
function collectPublicLayers() {
 return normalizePublicMapLayers([
  ...enabledCategories.value.map(id=>'poi:'+id),...enabledClusters.value.map(id=>'ce:'+id),...enabledNatural.value.map(id=>'natural:'+id),...enabledReferences.value.map(id=>'ref:'+id),
  ...(rasterRoadPilotEnabled.value&&isVectorMap.value?['roads:raster-pilot']:[]),...(ceOriginsEnabled.value&&mapMode.value==='cartographic'?['origins:ce']:[]),...(lootExtentsEnabled.value?['loot-extents']:[]),...(exactVegetationEnabled.value?['exact-vegetation']:[]),...(spawnLabelsEnabled.value?['labels:spawn']:[]),...(buildingEnabled.value?['building-bounds']:[]),...(estimatedEnabled.value?['estimated-y']:[]),...(tiersEnabled.value?['tier']:[]),...(usageSelection.value?[usageSelection.value]:[]),...(seasonalEnabled.value?[seasonalSelectedLayerId.value]:[])
 ])
}
async function shareView(includeLayers=false) {
  if (!map) return
  const center = map.getCenter()
  const size = terrain.value.size
  if(!panelOpen.value||panelTab.value!=='info')openPanel('info')
  sharedUrl.value = buildSharedViewUrl(window.location.href, { region: terrainId.value, mode: mapMode.value, x: Math.max(0, Math.min(center.lng, size)), z: Math.max(0, Math.min(center.lat, size)), zoom: map.getZoom(), ...(includeLayers?{layers:collectPublicLayers()}:{}) })
  try {
    await navigator.clipboard.writeText(sharedUrl.value)
    notice.value = includeLayers?'Ссылка со слоями скопирована. Личные метки не включены.':'Ссылка скопирована. Личные метки не включены.'
  } catch { notice.value = 'Скопируйте ссылку из поля. Личные метки не включены.' }
}

function exportRoutes() {
  if (!routeSession || routeBusy.value || routeConflict.value || routeWriteState.value==='unverified') return
  // Only export a known, current saved list; never label a stale view as a backup.
  try {
    if (localStorage.getItem(routeSession.key)!==routeSession.raw) { markRouteConflict(); return }
  } catch { markRouteUnverified();routeTransferStatus.value='Не удалось прочитать сохранённые маршруты.'; return }
  const content = encodeRouteFile(terrainId.value, routeWorkspace.value.routes)
  const url = URL.createObjectURL(new Blob([content], {type:'application/json'}))
  const anchor=document.createElement('a')
  anchor.href=url; anchor.download='dayz-helper-'+terrainId.value+'-routes.json'; anchor.click()
  window.setTimeout(()=>URL.revokeObjectURL(url),1000)
  routeTransferStatus.value='Резервная копия сохранённых маршрутов подготовлена.'
}
async function previewRouteImport(event: Event) {
  const input=event.target as HTMLInputElement
  const file=input.files?.[0]
  input.value=''
  if (!file || routeBusy.value) return
  const requestId=++routeImportRequest, region=terrainId.value, size=terrain.value.size
  routeImport.value=null; routeTransferStatus.value=''
  try {
    if (file.size>routeFileLimit) throw new Error('Файл маршрутов превышает 1 МБ.')
    const routes=decodeRouteFile(await file.text(),region,size)
    if (requestId!==routeImportRequest || terrainId.value!==region) return
    routeImport.value={region,routes}
    routeTransferStatus.value='Проверьте количество перед добавлением. Существующие маршруты и черновик не изменятся.'
  } catch (error) {
    if (requestId!==routeImportRequest || terrainId.value!==region) return
    routeTransferStatus.value=error instanceof Error?error.message:'Не удалось прочитать файл маршрутов.'
  }
}
function applyRouteImport() {
  const pending = routeImport.value
  if (!pending || pending.region!==terrainId.value) return
  runRouteMutation(async session => {
    try {
      const proposed = cloneRouteWorkspace(routeWorkspace.value)
      const before=proposed.routes.length
      proposed.routes=mergeRouteImport(proposed.routes,pending.routes,()=>crypto.randomUUID())
      const added=proposed.routes.length-before
      if (!added) {
        try {
          if (localStorage.getItem(session.key)!==session.raw) { markRouteConflict(); return }
          routeTransferStatus.value='Новых маршрутов нет.'
        } catch { markRouteUnverified() }
        return
      }
      if (!await commitRouteWorkspace(session,proposed)) {
        if (isRouteSessionCurrent(session)) routeTransferStatus.value='Импорт не сохранён. Повторите после восстановления записи.'
        return
      }
      adoptRouteWorkspace(proposed)
      routeImport.value=null
      routeTransferStatus.value=routeConflict.value
        ? 'Импорт записан, но данные уже изменились в другой вкладке. Обновите список перед следующей операцией.'
        : routeWriteState.value==='unverified'
          ? 'Импорт записан; не удалось проверить текущее состояние хранилища. Обновите список.'
          : 'Добавлено маршрутов: '+added+'. Черновик и метки не изменены.'
    } catch(error) {
      if (isRouteSessionCurrent(session)) routeTransferStatus.value=error instanceof Error?error.message:'Не удалось добавить маршруты.'
    }
  })
}

function exportMarkers() {
  if (markerBusy.value || !checkMarkerBase()) return
  const content = encodeMarkerFile(terrainId.value, personal.value.markers)
  const url = URL.createObjectURL(new Blob([content], { type: 'application/json' }))
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = 'dayz-helper-' + terrainId.value + '-markers.json'
  anchor.click()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
  notice.value = 'Файл меток подготовлен. Он содержит координаты и названия ваших меток.'
}

async function importMarkers(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file || markerBusy.value || markerPendingImport.value || markerRetryFile.value) return
  await readMarkerImport(file)
}

async function readMarkerImport(file: File) {
  const generation = markerGeneration, region = terrainId.value
  markerBusy.value = true
  markerReadingFile = file
  try {
    if (file.size > markerFileLimit) throw new Error(markerFileLimitMessage)
    const imported = decodeMarkerFile(await file.text(), region)
    if (generation !== markerGeneration || terrainId.value !== region) return
    markerPendingImport.value = {region, markers: imported}
  } catch (error) {
    if (generation === markerGeneration && terrainId.value === region) notice.value = error instanceof Error ? error.message : 'Не удалось прочитать файл меток.'
  } finally {
    if (generation === markerGeneration && terrainId.value === region) {
      markerBusy.value = false
      markerReadingFile = null
    }
  }
  if (generation === markerGeneration && terrainId.value === region && markerPendingImport.value) await applyPendingMarkerImport()
}

function cancelPendingMarkerImport() {
  if (markerBusy.value) return
  markerPendingImport.value = null
  markerRetryFile.value = null
}

async function applyPendingMarkerImport() {
  if (markerBusy.value || markerStorageBlocked.value) return
  const file = markerRetryFile.value
  if (file) {
    markerRetryFile.value = null
    await readMarkerImport(file)
    return
  }
  const pending = markerPendingImport.value
  if (!pending || pending.region !== terrainId.value || markerBusy.value) return
  const generation = markerGeneration
  if (markerStorageBlocked.value) return
  try {
    const markers = personal.value.markers
    const keys = new Set(markers.map(mark => JSON.stringify([mark.label, mark.x, mark.y])))
    const added: PersonalMarker[] = []
    for (const mark of pending.markers) {
      const key = JSON.stringify([mark.label, mark.x, mark.z])
      if (keys.has(key)) continue
      keys.add(key)
      added.push({ id: crypto.randomUUID(), label: mark.label, x: mark.x, y: mark.z })
    }
    if (markers.length + added.length > 1000) throw new Error('Импорт превысит предел в 1000 меток. Существующие метки не изменены.')
    // Recheck even a no-op import: another tab may have removed a previously
    // matching marker. Never report stale duplicates as the current result.
    if (added.length ? !(await writeMarkerSnapshot({...personal.value, markers:[...markers,...added]})) : !checkMarkerBase()) return
    if (generation !== markerGeneration || markerPendingImport.value !== pending) return
    markerPendingImport.value = null
    noticeMarkerSuccess('Добавлено меток: ' + added.length + '. Дубликаты пропущены: ' + (pending.markers.length - added.length) + '.')
  } catch (error) {
    if (generation === markerGeneration) {
      // Invalid/over-limit imports can be selected again after adjusting the list.
      markerPendingImport.value = null
      notice.value = error instanceof Error ? error.message : 'Не удалось добавить метки.'
    }
  }
}

function applyRegionMetadata(result: MapData, preserveChoices = false) {
  data.value = result
  if (preserveChoices) {
    baseCategories.value = baseCategories.value.filter(id => categoryById.value.has(id))
    if (!result.tierOverlay) baseTier.value = false
  } else {
    let saved: string[] | null = null
    try {
      const raw = localStorage.getItem('dayz-map-layers:' + terrainId.value)
      if (raw) {
        const list = JSON.parse(raw)
        if (Array.isArray(list)) saved = list.filter(item => typeof item === 'string' && categoryById.value.has(item))
      }
    } catch { /* Local preferences optional */ }
    if (saved) baseCategories.value = saved
    else baseCategories.value = result.categories.filter(category=>layerPresets[0].ids.includes(category.id)&&category.count>0).map(category=>category.id)
    try { baseTier.value = !!result.tierOverlay && localStorage.getItem('dayz-map-tiers:' + terrainId.value) === 'true' } catch { /* optional preferences */ }
  }
  dataStatus.value = 'ready'
  drawTiers()
  drawObjects()
}

async function vectorManifest() {
  if (vectorManifestPromise) return vectorManifestPromise
  const controller = new AbortController()
  vectorManifestRequest = controller
  const timeout = window.setTimeout(() => controller.abort(), 6500)
  vectorManifestPromise = fetch('/maps/vector/manifest.json', { signal: controller.signal }).then(response => {
    if (!response.ok) throw new Error('Viewport index unavailable')
    return response.json()
  }).catch(error => {
    vectorManifestPromise = undefined
    throw error
  }).finally(() => window.clearTimeout(timeout))
  return vectorManifestPromise
}

function canStartOverview(){
  const region=terrainId.value
  if(!isOverviewRegion(region))return false
  if(layerOverride.value!==null)return categoriesCoveredByOverview(overridden('poi:'),region)
  try {
    const saved=JSON.parse(localStorage.getItem('dayz-map-layers:'+region)??'null')
    if(Array.isArray(saved))return categoriesCoveredByOverview(saved.filter(id=>typeof id==='string'),region)
  } catch { /* Optional saved preferences */ }
  return true
}

// Keep overview metadata and partial data distinct from fullDataReady and the
// full-file hash. Promotion uses the ordinary detail shard path; an unknown or
// obsolete manifest falls back to the original full exact bytes.
async function promoteOverview(){
  const overview=pointOverview.value,id=activeRequest
  if(!overviewMode.value||!overview||!map||map.getZoom()<-3||fullLoading.value||overviewPromotionId===id)return
  overviewPromotionId=id
  try {
    let spec:VectorRegion|null=null
    try { spec=parseVectorRegion(await vectorManifest(),overview.region,overview.worldSize) }
    catch { /* Full regional file fallback. */ }
    if(id!==activeRequest||terrainId.value!==overview.region||pointOverview.value!==overview||fullDataReady.value||fullLoading.value||!map||map.getZoom()<-3)return
    if(!overviewCoverageComplete.value||!spec||spec.revision!==overview.revision||spec.pointDataSha256!==overview.pointDataSha256||spec.pointCount!==overview.pointCount){await ensureFullData();return}
    const tier=spec.tierOverlay as MapData['tierOverlay']
    const tierOverlay=tier?.url==='/maps/data/'+overview.region+'-tiers.webp'&&Array.isArray(tier.legend)?tier:undefined
    vectorRegion.value=spec
    // Keep already verified basic points visible until the new viewport
    // response succeeds. That response replaces them atomically.
    applyRegionMetadata({revision:spec.revision,categories:spec.categories,points:[],tierOverlay},true)
    await loadViewport()
  } finally {
    if(overviewPromotionId===id){overviewPromotionId=-1;refreshOverviewCoverage()}
  }
}
function refreshOverviewCoverage(){
  if(!overviewMode.value||fullLoading.value||fullError.value)return
  if(!overviewCoverageComplete.value){void ensureFullData();return}
  if(!map)return
  if(map.getZoom()>=-3){
    if(vectorRegion.value)void loadViewport()
    else void promoteOverview()
  }else if(vectorRegion.value){
    // Zoomed back before a detail response arrived: discard only the pending
    // viewport request, not the still-complete basic overview.
    stopViewport();vectorRegion.value=null
  }
}
function retryOverviewCoverage(){fullError.value=false;viewportError.value=false;stopViewport();refreshOverviewCoverage()}

// Only a regional basic session that actually loaded the overview can
// demote. Explicit full-data escalation (including shard fallback) retires
// the retained subset, and detail-first links preserve their old behavior.
function restorePointOverview():boolean {
  const overview=retainedOverview
  if(!overview||terrainId.value!==overview.region||!map||map.getZoom()>=-3||!vectorMode.value||
    fullLoading.value||fullError.value||!overviewCoverageComplete.value)return false
  stopViewport()
  vectorRegion.value=null
  pointOverview.value=overview
  viewportPoints.value=overview.points
  viewportError.value=false
  // Return the original verified metadata as well as the points. Layer
  // preferences and full-file readiness/hash are not part of this transition.
  data.value={revision:overview.revision,categories:overview.categories,points:[],tierOverlay:overview.tierOverlay}
  drawTiers()
  return true
}

function stopViewport() {
  viewportRequestId++
  viewportRequest?.abort()
  viewportRequest = undefined
  viewportKey = ''
}

async function loadViewport() {
  const region = vectorRegion.value
  if (!map || fullDataReady.value || !region || region.region !== terrainId.value) return
  const view = map.getBounds().pad(0.10)
  const box = { west: view.getWest(), south: view.getSouth(), east: view.getEast(), north: view.getNorth() }
  const key = region.region + ':' + Object.values(box).map(value => value.toFixed(1)).join(':')
  if (viewportKey === key) return
  viewportKey = key
  viewportRequest?.abort()
  const controller = new AbortController()
  viewportRequest = controller
  const id = ++viewportRequestId
  try {
    const result = await viewportLoader.load(region, box, { signal: controller.signal })
    if (id !== viewportRequestId || fullDataReady.value || vectorRegion.value !== region || terrainId.value !== region.region) return
    viewportPoints.value = result.points
    pointOverview.value = null
    viewportError.value = false
    drawObjects()
  } catch {
    if (id === viewportRequestId && !controller.signal.aborted && terrainId.value === region.region) {
      // Stale/unavailable shards: prefer the complete verified dataset rather than showing holes.
      const ok = await ensureFullData()
      if (!ok && terrainId.value === region.region) viewportError.value = true
    }
  }
}
function retryViewport() { viewportKey = ''; viewportError.value = false; loadViewport() }

async function ensureFullData(): Promise<boolean> {
  if (fullDataReady.value) return true
  const id = activeRequest, region = terrainId.value
  if (fullPromise && fullPromiseId === id) return fullPromise
  // A full request is an escalation, even if it fails. Never silently demote
  // during or after an explicit search/compatibility/coverage fallback.
  retainedOverview=null
  fullLoading.value = true
  fullError.value = false
  request?.abort()
  const controller = new AbortController()
  request = controller
  fullPromiseId = id
  const pending = (async () => {
    try {
      const response = await fetch('/maps/data/' + region + '.json', { signal: controller.signal })
      if (!response.ok) throw new Error('Data unavailable')
      const bytes = await response.arrayBuffer()
      const result = JSON.parse(new TextDecoder().decode(bytes)) as MapData
      let hash = ''
      try {
        const digest = await crypto.subtle.digest('SHA-256', bytes)
        hash = Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, '0')).join('')
      } catch { /* Broad categories remain available where hashing is unsupported. */ }
      if (!Array.isArray(result.points) || !Array.isArray(result.categories)) throw new Error('Invalid map data')
      if (id !== activeRequest || terrainId.value !== region) return false
      const preserveChoices = dataStatus.value === 'ready'
      // The exact full bytes supersede any viewport metadata, including a stale manifest.
      fullDataReady.value = true
      pointDataHash.value = hash
      fullRegionCache.delete(region)
      fullRegionCache.set(region, { data: result, hash })
      while (fullRegionCache.size > 2) fullRegionCache.delete(fullRegionCache.keys().next().value!)
      stopViewport()
      vectorRegion.value = null
      pointOverview.value = null
      viewportPoints.value = []
      viewportError.value = false
      applyRegionMetadata(result, preserveChoices)
      return true
    } catch {
      if (id === activeRequest) {
        fullError.value = true
        if (!vectorMode.value && !overviewMode.value) dataStatus.value = 'error'
      }
      return false
    } finally {
      if (id === activeRequest) fullLoading.value = false
    }
  })()
  fullPromise = pending
  try { return await pending } finally { if (fullPromise === pending) fullPromise = undefined }
}

async function loadData() {
  request?.abort()
  stopViewport()
  const id = ++activeRequest, region = terrainId.value
  dataStatus.value = 'loading'
  fullDataReady.value = false
  fullLoading.value = false
  fullError.value = false
  vectorRegion.value = null
  pointOverview.value = null
  retainedOverview=null
  overviewPromotionId=-1
  viewportPoints.value = []
  viewportError.value = false
  pointDataHash.value = ''
  resetCompatibility()
  baseTier.value = false
  drawTiers()
  data.value = emptyData()
  baseCategories.value = []
  resetQuickSearch()
  objectQuery.value = ''
  layerQuery.value=''
  selectionLayer?.clearLayers()
  drawObjects()

  const cached = fullRegionCache.get(region)
  if (cached) {
    fullRegionCache.delete(region)
    fullRegionCache.set(region, cached)
    fullDataReady.value = true
    pointDataHash.value = cached.hash
    applyRegionMetadata(cached.data)
    return
  }
  // At overview zoom, all basic points in supported regions fit in a small independent
  // source-bound asset. Explicit saved non-basic choices take the full path.
  if(map&&map.getZoom()<-3&&isOverviewRegion(region)&&canStartOverview()){
    const controller=new AbortController();request=controller
    try {
      const response=await fetch(overviewUrl(region)!,{signal:controller.signal})
      if(!response.ok)throw new Error('Overview unavailable')
      const subset=parseRegionalOverview(await response.json(),region)
      if(id!==activeRequest||terrainId.value!==region||controller.signal.aborted||fullDataReady.value)return
      retainedOverview=subset
      pointOverview.value=subset
      viewportPoints.value=subset.points
      applyRegionMetadata({revision:subset.revision,categories:subset.categories,points:[],tierOverlay:subset.tierOverlay})
      refreshOverviewCoverage()
      return
    }catch{if(id!==activeRequest||controller.signal.aborted)return /* stale/aborted */}
  }
  // Non-basic or unavailable overviews fall back to the full regional file;
  // detailed direct links still request only the visible shards first.
  if (map && map.getZoom() >= -3) {
    try {
      const spec = parseVectorRegion(await vectorManifest(), region, terrain.value.size)
      if (id !== activeRequest || terrainId.value !== region) return
      if (spec) {
        const tier = spec.tierOverlay as MapData['tierOverlay']
        const tierOverlay = tier?.url === '/maps/data/' + region + '-tiers.webp' && Array.isArray(tier.legend) ? tier : undefined
        vectorRegion.value = spec
        applyRegionMetadata({ revision: spec.revision, categories: spec.categories, points: [], tierOverlay })
        await loadViewport()
        return
      }
    } catch { /* The full regional dataset is the fallback. */ }
  }
  if (id === activeRequest) await ensureFullData()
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
    // A failed overlay in a temporary recipe view must not update a
    // previously saved personal Tier choice.
    if (temporaryIngredientEntry && !ingredientTierEdited) {
      if (layerOverride.value === null) baseTier.value = false
      else layerOverride.value = layerOverride.value.filter(id => id !== 'tier')
    } else tiersEnabled.value = false
  }).addTo(map)
}
watch(tiersEnabled, drawTiers)
watch(baseTier,()=>{if(dataStatus.value!=='ready'||layerOverride.value!==null||(temporaryIngredientEntry&&!ingredientTierEdited))return;try{localStorage.setItem('dayz-map-tiers:'+terrainId.value,String(baseTier.value))}catch{/* optional */}})

function popupText(point: MapPoint, quick?: QuickSearchHit, nearbyOrigin?:QuickSearchHit) {
  const wrapper = document.createElement('div')
  const heading = document.createElement('strong')
  heading.textContent = quick?.title??point.displayLabel??point.label
  wrapper.append(heading)
  if(quick){const note=document.createElement('p');note.textContent=quickSearchEntryDescription(terrainId.value,quick);wrapper.append(note)}
  if(point.eventGroup){const eventNote=document.createElement('p');eventNote.textContent='Группа возможного события CE: '+point.eventGroup+'. Не центр населённого пункта и не гарантия появления.';wrapper.append(eventNote)}
  const detail = document.createElement('div')
  const category = document.createElement('div')
  category.textContent = categoryById.value.get(point.category)?.label ?? point.category
  wrapper.append(category)
  detail.textContent = point.detail ? 'Класс: ' + point.detail : 'Объект CE'
  wrapper.append(detail)
  const coords = document.createElement('div')
  coords.textContent = 'X ' + point.x + ' · Z ' + point.z
  wrapper.append(coords)
  // Only a named quick-search anchor can expose the service actions. They use
  // its source coordinates rather than the map centre (which can autopan).
  const index=quickIndex.value
  if(quick&&index&&index.region===terrainId.value){
    const current=()=>wrapper.isConnected&&quickIndex.value===index&&terrainId.value===index.region
    const action=(label:string,callback:()=>void)=>{
      const element=document.createElement('button')
      element.type='button';element.className='popup-action popup-nearby-action';element.textContent=label
      element.addEventListener('click',()=>{if(current())callback()})
      wrapper.append(element)
    }
    if(nearbyOrigin){
      const note=document.createElement('div')
      note.className='popup-nearby-note'
      const bearing=mapBearingDegrees(nearbyOrigin.point,quick.point)
      note.textContent='От ориентира «'+nearbyOrigin.title+'» (X '+nearbyOrigin.point.x+' · Z '+nearbyOrigin.point.z+'): '+Math.round(quick.distance)+' м по прямой'+(bearing===null?'':' · '+bearing+'° от севера карты')+'. Не положение игрока.'
      wrapper.append(note)
      action('К району «'+nearbyOrigin.title+'»',()=>focusObject(nearbyOrigin.point,nearbyOrigin))
    }else if(quick.kind==='area'){
      const nearest=findNearestQuickServices(index,quick)
      if(nearest.length){
        const note=document.createElement('div')
        note.className='popup-nearby-note'
        note.textContent='По прямой от ориентира, не от игрока. Водная инфраструктура не считается колонкой.'
        wrapper.append(note)
        for(const hit of nearest)action((hit.kind==='water'?'Ближайшая колонка':'Ближайшая заправка')+' · '+Math.round(hit.distance)+' м',()=>focusObject(hit.point,hit,quick))
      }
    }
  }
  const compat = compatibilityData.value
  if (compatibilityStatus.value === 'ready' && compat && fullDataReady.value && compat.classes[point.label]) {
    const index = data.value.points.indexOf(point)
    if (index >= 0) {
      const area = compat.areaUsageKeys.filter((_, bit) => (compat.pointAreaUsages[index] & (1 << bit)) !== 0)
      const tiers = compat.tierKeys.filter((_, bit) => (compat.pointTiers[index] & (1 << bit)) !== 0)
      const rule = compat.classes[point.label]
      const flags = document.createElement('div')
      flags.className = 'popup-ce-flags'
      for (const [label, values] of [['Usage группы', rule.usages], ['Usage области CE', area], ['Tier области CE', tiers]] as const) {
        const row = document.createElement('div')
        row.textContent = label + ': ' + (values.length ? values.join(', ') : 'не задан')
        flags.append(row)
      }
      const note = document.createElement('small')
      note.textContent = 'Флаги из проверенных конфигураций, не наличие лута.'
      flags.append(note)
      wrapper.append(flags)
    }
  }
  const button = document.createElement('button')
  button.type = 'button'
  button.textContent = 'Создать метку здесь'
  button.className = 'popup-action'
  const region = terrainId.value
  button.addEventListener('click', () => {
    if (!wrapper.isConnected || region !== terrainId.value || !inside(point.x,point.z)) return
    switchPanelTab('markers')
    panelOpen.value = true
    map?.closePopup()
    if (!canReplaceMarkerDraft()) {
      nextTick(() => markerNameInput.value?.focus({ preventScroll: false }))
      return
    }
    setCoordinates(point.x, point.z)
    markerLabel.value = (quick?.title??point.displayLabel??point.label).slice(0, 80)
    nextTick(() => markerNameInput.value?.focus({ preventScroll: false }))
  })
  wrapper.append(button)
  return wrapper
}

type PoiGroup = { points: MapPoint[]; sumX: number; sumZ: number; counts: Map<string, number> }

function createPoiBadge(category: MapCategory | undefined, count = 0, mixed = false) {
  const badge = document.createElement('span')
  badge.className = 'poi-badge ' + (count ? 'poi-cluster' : 'poi-single') + ' poi-shape-' + (mixed ? 'event' : poiShape(category?.id ?? ''))
  badge.style.backgroundColor = mixed ? '#d2d6ad' : validPoiColor(category?.color ?? '#d1d6c6')
  if (!mixed) {
    const pictogram = document.createElement('img')
    pictogram.src = poiIcon(category?.id ?? '')
    pictogram.alt = ''
    pictogram.setAttribute('aria-hidden', 'true')
    badge.append(pictogram)
  }
  if (count) {
    const number = document.createElement('strong')
    number.textContent = count > 999 ? '999+' : String(count)
    badge.append(number)
  }
  return badge
}

function clusterPopup(group: PoiGroup, center: L.LatLng) {
  const wrapper = document.createElement('div')
  const heading = document.createElement('strong')
  heading.textContent = 'Объектов в группе: ' + group.points.length.toLocaleString('ru-RU')
  wrapper.append(heading)
  const list = document.createElement('ul')
  for (const [id, count] of [...group.counts].sort((a, b) => b[1] - a[1])) {
    const row = document.createElement('li')
    row.textContent = (categoryById.value.get(id)?.label ?? id) + ': ' + count.toLocaleString('ru-RU')
    list.append(row)
  }
  wrapper.append(list)
  if (!isVectorMap.value) {
    const button = document.createElement('button')
    button.type = 'button'
    button.className = 'popup-action'
    button.textContent = 'Открыть подробную схему здесь'
    button.addEventListener('click', () => {
      map?.closePopup()
      setMapMode(terrainId.value==='chernarus'?'cartographic':'schematic')
      map?.setView(center, Math.max(-1, map.getZoom()), { animate: false })
    })
    wrapper.append(button)
  }
  const unique = new Set<string>()
  for (const point of group.points) {
    if (unique.has(point.label) || unique.size >= 8) continue
    unique.add(point.label)
    const button = document.createElement('button')
    button.type = 'button'
    button.className = 'popup-action'
    button.textContent = point.displayLabel??point.label
    button.addEventListener('click', () => focusObject(point))
    wrapper.append(button)
  }
  return wrapper
}

function drawObjects() {
  // Coalesce multiple Leaflet move/zoom notifications into a single viewport render.
  if (!map || objectDrawFrame !== undefined) return
  objectDrawFrame = requestAnimationFrame(() => { objectDrawFrame = undefined; renderObjects() })
}

function renderObjects() {
  objectsLayer?.clearLayers()
  ceOriginLayer?.clearLayers()
  contextLabelLayer?.clearLayers()
  visibleCount.value = 0
  renderedCount.value = 0
  clusterCount.value = 0
  clipped.value = false
  if (!map || !objectsLayer || !objectsRenderer) return
  const view = map.getBounds().pad(0.08)
  const zoom = map.getZoom()
  const selected = new Set(activeLegend.value.map(category => category.id))
  const labelCells = new Set<string>()
  const occupied:ScreenRect[]=[]
  const contextPriority=terrainId.value==='chernarus'&&isVectorMap.value&&(spawnLabelsEnabled.value||enabledReferences.value.includes('reference'))
  const serviceCandidates:MapPoint[]=[]
  const refined = lootFilterActive.value && refinedLootActive.value ? refinedCandidateIndexes.value : null
  const groups = new Map<string, PoiGroup>()
  const compact=mapMode.value==='cartographic'
  const cellSize = compact?(zoom>=-1?17:zoom>=-3?25:42):zoom >= -1 ? 34 : zoom >= -3 ? 46 : 62
  const meanScale = Math.pow(2, zoom)
  const canvas = objectsRenderer
  let circles = 0
  let visible = 0
  let clusters = 0
  const sourcePoints=fullDataReady.value?data.value.points:viewportPoints.value
  drawCeOrigins(sourcePoints)
  const points = fullDataReady.value ? data.value.points.entries() : viewportPoints.value.map(point => [point.sourceIndex, point] as const)
  for (const [index, point] of points) {
    if (refined && !refined.has(index)) continue
    if (!selected.has(point.category) || !inside(point.x, point.z)) continue
    const category = categoryById.value.get(point.category)
    if (!category) continue
    const radius = point.radius ?? 0
    if (point.x + radius < view.getWest() || point.x - radius > view.getEast() || point.z + radius < view.getSouth() || point.z - radius > view.getNorth()) continue
    visible++
    const key = Math.floor(point.x * meanScale / cellSize) + ':' + Math.floor(point.z * meanScale / cellSize)
    const group = groups.get(key) ?? { points: [], sumX: 0, sumZ: 0, counts: new Map<string, number>() }
    group.points.push(point)
    group.sumX += point.x
    group.sumZ += point.z
    group.counts.set(point.category, (group.counts.get(point.category) ?? 0) + 1)
    groups.set(key, group)
    // Keep verified radius areas visible where sparse, without creating thousands of large polygons.
    if (point.radius && point.radius > 0 && circles < 120 && (category.count <= 100 || zoom >= -2)) {
      L.circle([point.z, point.x], { renderer: canvas, pane: 'objectsPane', radius: point.radius, fillColor: validPoiColor(category.color), fillOpacity: 0.13, color: validPoiColor(category.color), weight: 1.2, interactive: false }).addTo(objectsLayer)
      circles++
    }
  }
  visibleCount.value = visible
  clipped.value = groups.size > 500
  // Highest-density groups first when the device viewport contains more than our DOM cap.
  const priority=new Set(['water','fuel','medic','police','firefighter','military','landmark','contamination'])
  const rank=(g:PoiGroup)=>compact&&g.points.some(p=>priority.has(p.category))?1:0
  const sorted = [...groups.values()].sort((a, b) => rank(b)-rank(a)||b.points.length-a.points.length).slice(0,500)
  for (const group of sorted) {
    const count = group.points.length
    const point = group.points[0]
    const center = L.latLng(group.sumZ / count, group.sumX / count)
    const category = categoryById.value.get(point.category)
    const multi = count > 1
    const badge = createPoiBadge(category, multi ? count : 0, group.counts.size > 1)
    const size = compact?(multi?(group.counts.size>1?19:26):15):multi?(group.counts.size>1?31:48):25
    const height=compact?(multi?19:15):multi?31:25
    const pixel=map.latLngToContainerPoint(center)
    occupied.push({left:pixel.x-size/2-3,top:pixel.y-height/2-3,right:pixel.x+size/2+3,bottom:pixel.y+height/2+3})
    const icon = L.divIcon({ html: badge, className: 'dayz-poi-icon'+(compact?' dayz-poi-compact':''), iconSize: [size, height], iconAnchor: [size / 2, height / 2], popupAnchor: [0, -height / 2] })
    const marker = L.marker(center, {
      pane: 'poiPane', icon, interactive: tool.value === 'select', keyboard: tool.value === 'select',
      title: multi ? 'Группа объектов: ' + count : (point.displayLabel??point.label), riseOnHover: true,
    }).addTo(objectsLayer)
    if (multi) {
      clusters++
      if (tool.value === 'select') marker.on('click', () => {
        if (!map) return
        const current = map.getZoom()
        if (current < map.getMaxZoom() - 0.001) {
          map.setView(center, Math.min(map.getMaxZoom(), current + 1.25), { animate: false })
        } else L.popup().setLatLng(center).setContent(clusterPopup(group, center)).openOn(map)
      })
    } else {
      if (tool.value === 'select') marker.on('click', () => { if (map) { setCoordinates(point.x,point.z); L.popup().setLatLng(center).setContent(popupText(point)).openOn(map) } })
      if(contextPriority&&zoom>=0&&!point.radius&&['water','fuel'].includes(point.category))serviceCandidates.push(point)
      if (zoom >= -1 && labelCells.size < 60 && !point.radius && !contextPriority) {
        const px = map.latLngToContainerPoint([point.z, point.x])
        const cell = Math.floor(px.x / 155) + ':' + Math.floor(px.y / 40)
        if (!labelCells.has(cell)) {
          labelCells.add(cell)
          const label = document.createElement('span')
          label.textContent = point.displayLabel??point.label
          marker.bindTooltip(label, { permanent: true, direction: 'right', offset: [10, 0], className: 'object-text-label', opacity: .94 })
        }
      }
    }
  }
  renderedCount.value = sorted.length
  clusterCount.value = clusters
  drawContextLabels(occupied)
  if(contextPriority)drawServiceCaptions(serviceCandidates,occupied)
}

function drawCeOrigins(points:readonly MapPoint[]){
 if(!map||!ceOriginLayer||!ceOriginRenderer||mapMode.value!=='cartographic'||!ceOriginsEnabled.value||map.getZoom()<-1.5)return
 const view=map.getBounds().pad(.04),zoom=map.getZoom(),scale=2**zoom
 const seen=new Set<string>(),pixels=new Set<string>()
 let count=0
 for(const point of points){
  const className=point.label.startsWith('Land_')?point.label:point.detail?.startsWith('Land_')?point.detail:null
  if(!className||!inside(point.x,point.z)||!view.contains([point.z,point.x]))continue
  const key=className+':'+point.x+':'+point.z
  const pixel=Math.floor(point.x*scale/3)+':'+Math.floor(point.z*scale/3)
  if(seen.has(key)||pixels.has(pixel))continue
  seen.add(key);pixels.add(pixel)
  if(count>=2400)break
  const marker=L.circleMarker([point.z,point.x],{renderer:ceOriginRenderer,pane:'ceOriginPane',radius:zoom>=0?2:1.55,stroke:false,fillColor:'#777a73',fillOpacity:.72,interactive:tool.value==='select',bubblingMouseEvents:false})
  if(tool.value==='select')marker.bindPopup(()=>popupText(point)).on('click',()=>setCoordinates(point.x,point.z))
  marker.addTo(ceOriginLayer);count++
 }
}
function drawContextLabels(occupied:ScreenRect[]) {
  if(!map||!contextLabelLayer||terrainId.value!=='chernarus'||!isVectorMap.value||map.getZoom()<-4.25||(!spawnLabelsEnabled.value&&!enabledReferences.value.includes('reference')))return
  const view=map.getBounds(),size=map.getSize()
  // Reserve actual viewport controls, including the scale bar (not only zoom).
  const container=map.getContainer(),box=container.getBoundingClientRect()
  for(const control of container.querySelectorAll('.leaflet-control')){
    const r=control.getBoundingClientRect()
    if(r.width&&r.height)occupied.push({left:r.left-box.left-3,top:r.top-box.top-3,right:r.right-box.left+3,bottom:r.bottom-box.top+3})
  }
  for(const mark of filteredMarkers.value){
    if(!view.contains([mark.y,mark.x]))continue
    const px=map.latLngToContainerPoint([mark.y,mark.x])
    occupied.push({left:px.x-11,top:px.y-11,right:px.x+11,bottom:px.y+11})
  }
  for(const point of referencePoints.value){
    if(!view.contains([point.z,point.x]))continue
    const px=map.latLngToContainerPoint([point.z,point.x])
    occupied.push({left:px.x-9,top:px.y-9,right:px.x+9,bottom:px.y+9})
  }
 const visible=(x:number,z:number)=>view.contains([z,x])
  const anchors:PlaceAnchor[]=spawnLabelsEnabled.value?spawnAnchorData.value.filter(point=>visible(point.x,point.z)):[]
 const measure=document.createElement('canvas').getContext('2d')
 if(measure)measure.font='650 11px '+getComputedStyle(map.getContainer()).fontFamily
  if(enabledReferences.value.includes('reference'))for(const point of referencePoints.value)if(point.kind==='reference'&&visible(point.x,point.z))anchors.push({id:point.id,name:point.label,x:point.x,z:point.z,source:'reference'})
  let shown=0
  for(const anchor of anchors){
    if(shown>=30)break
    const px=map.latLngToContainerPoint([anchor.z,anchor.x])
    const text=anchor.name+(anchor.source==='spawn'?' · район спавна':' · ориентир')
    const width=Math.min(230,Math.max(96,Math.ceil((measure?.measureText(text).width??text.length*7)+22))),height=23
    const rect=placeLabelRect(px.x,px.y,width,height,{width:size.x,height:size.y},occupied)
    if(!rect)continue
    occupied.push({left:rect.left-3,top:rect.top-3,right:rect.right+3,bottom:rect.bottom+3})
    if(anchor.source==='spawn')L.circleMarker([anchor.z,anchor.x],{radius:2.5,color:'#e6ddb7',fillColor:'#273329',fillOpacity:1,weight:1,interactive:false}).addTo(contextLabelLayer)
    const label=document.createElement('span');label.className='context-place-label '+(anchor.source==='spawn'?'context-spawn-label':'context-reference-label')
    label.textContent=text;label.title=anchor.source==='spawn'?'Именованная группа появления CE, не центр поселения':'Ориентир разработчиков, не центр поселения'
    const marker=L.marker([anchor.z,anchor.x],{pane:'contextLabelPane',icon:L.divIcon({html:label,className:'context-place-icon',iconSize:[width,height],iconAnchor:[px.x-rect.left,px.y-rect.top]}),interactive:tool.value==='select',keyboard:tool.value==='select',title:label.title}).addTo(contextLabelLayer)
    if(tool.value==='select')marker.on('click',()=>{
      if(anchor.point){if(map){setCoordinates(anchor.x,anchor.z);L.popup().setLatLng([anchor.z,anchor.x]).setContent(popupText(anchor.point)).openOn(map)}}
      else {const point=referencePoints.value.find(p=>p.id===anchor.id);if(point&&map){setCoordinates(point.x,point.z);L.popup().setLatLng([anchor.z,anchor.x]).setContent(referencePopup(point)).openOn(map)}}
    })
    shown++
  }
}
// Only visible, existing singleton services. Context labels are placed first;
// no new source data, and no label when it cannot fit beside its real icon.
function drawServiceCaptions(points:readonly MapPoint[],occupied:ScreenRect[]){
 if(!map||!contextLabelLayer||map.getZoom()<0||!points.length)return
 const view=map.getBounds(),size=map.getSize(),center=map.getCenter()
 const measure=document.createElement('canvas').getContext('2d')
 if(measure)measure.font='650 11px '+getComputedStyle(map.getContainer()).fontFamily
 const candidates=points.filter(p=>view.contains([p.z,p.x])).sort((a,b)=>Math.hypot(a.x-center.lng,a.z-center.lat)-Math.hypot(b.x-center.lng,b.z-center.lat)||a.x-b.x||a.z-b.z)
 let shown=0
 for(const point of candidates){
  if(shown>=2)break
  const px=map.latLngToContainerPoint([point.z,point.x])
  const text=point.category==='water'?'Водяная колонка':'Заправ. сооружение'
  const width=Math.ceil((measure?.measureText(text).width??text.length*7)+16),height=23
  const rect=placeLabelRect(px.x,px.y,width,height,{width:size.x,height:size.y},occupied,mapMode.value==='cartographic'?12:18)
  if(!rect)continue
  occupied.push({left:rect.left-3,top:rect.top-3,right:rect.right+3,bottom:rect.bottom+3})
  const label=document.createElement('span');label.className='context-place-label context-service-caption'
  label.textContent=text;label.title=point.displayLabel??point.label
  const marker=L.marker([point.z,point.x],{pane:'contextLabelPane',icon:L.divIcon({html:label,className:'context-place-icon',iconSize:[width,height],iconAnchor:[px.x-rect.left,px.y-rect.top]}),interactive:tool.value==='select',keyboard:tool.value==='select',title:label.title}).addTo(contextLabelLayer)
  if(tool.value==='select')marker.on('click',()=>{if(map){setCoordinates(point.x,point.z);L.popup().setLatLng([point.z,point.x]).setContent(popupText(point)).openOn(map)}})
  shown++
 }
}
watch(spawnLabelsEnabled,()=>{if(spawnLabelsEnabled.value)loadSpawnAnchors();drawObjects()})
function drawSchematicGrid() {
  gridLayer?.clearLayers()
  if (!isVectorMap.value || !map || !gridLayer) return
  const view = map.getBounds()
  const west = Math.max(0, view.getWest()), east = Math.min(terrain.value.size, view.getEast())
  const south = Math.max(0, view.getSouth()), north = Math.min(terrain.value.size, view.getNorth())
  const metres = 110 / Math.pow(2, map.getZoom())
  const candidates = [25, 50, 100, 250, 500, 1000, 2500, 5000]
  const step = candidates.find(value => value >= metres) ?? 10000
  const style = { pane: 'gridPane', color: mapMode.value==='cartographic'?'#9b9f95':'#889078', opacity:mapMode.value==='cartographic' ? .22 : schematicContext.value ? .24 : .46, weight: 1, interactive: false }
  for (let x = Math.ceil(west / step) * step; x <= east; x += step) L.polyline([[south, x], [north, x]], style).addTo(gridLayer)
  for (let z = Math.ceil(south / step) * step; z <= north; z += step) L.polyline([[z, west], [z, east]], style).addTo(gridLayer)
  L.rectangle(bounds(), { ...style, fill: false, opacity: .9 }).addTo(gridLayer)
}

async function loadTileManifest() {
  if (manifestStatus.value !== 'idle') return
  manifestStatus.value = 'loading'
  const controller = new AbortController()
  tileManifestRequest = controller
  tileManifestTimer = window.setTimeout(() => controller.abort(), 6500)
  try {
    const response = await fetch('/maps/tiles/manifest.json', { signal: controller.signal })
    if (!response.ok) throw new Error('Tile manifest unavailable')
    const manifest = await response.json() as TileManifest
    if (manifest.schema !== 'dayz-leaflet-tiles-v2' || manifest.tileSize !== 256 || !Array.isArray(manifest.layers)) throw new Error('Invalid tile manifest')
    manifest.layers = manifest.layers.filter(spec => {
      const expected = dayzTerrains.find(item => item.id === spec.region)
      return !!expected && ['satellite', 'relief'].includes(spec.layer) &&
        spec.worldSize === expected.size && Number.isFinite(spec.sourcePixels) && spec.sourcePixels > 0 &&
        Number.isInteger(spec.minNativeZoom) && Number.isInteger(spec.maxNativeZoom) &&
        Number.isFinite(spec.maxDisplayZoom) &&
        spec.urlTemplate === '/maps/tiles/' + spec.region + '/' + spec.layer + '/z{z}/x{x}/y{y}.webp'
    })
    if (tileManifestRequest !== controller) return
    tileManifest.value = manifest
    manifestStatus.value = 'ready'
  } catch {
    if (tileManifestRequest === controller) manifestStatus.value = 'error'
  } finally {
    if (tileManifestTimer !== undefined) window.clearTimeout(tileManifestTimer)
    if (tileManifestRequest === controller && map) refreshMapView()
  }
}

function resetTiles() {
  const previous = tileLayer
  tileLayer = undefined
  tileKey = ''
  tileStatus.value = 'idle'
  previous?.remove()
}

function useRasterFallback() {
  if (!map) return
  if (mapMode.value === 'schematic') {
    // Preserve the exact view. The optional official overview remains behind
    // tiles while the native-resolution source loads, without changing zoom.
    if (schematicContext.value && (map.getZoom() >= Math.log2(1024 / terrain.value.size) || overlayStatus.value === 'error')) loadDetail()
    return
  }
  if (map.getZoom() > satelliteMaxZoom.value) {
    pendingDetailZoom = map.getZoom()
    map.setView(map.getCenter(), satelliteMaxZoom.value, { animate: false })
  }
  map.setMaxZoom(satelliteMaxZoom.value)
  if (mapMode.value === 'relief') {
    loadFullRelief()
  } else if (pendingDetailZoom !== null || map.getZoom() >= Math.log2(1024 / terrain.value.size) || overlayStatus.value === 'error') {
    loadDetail()
  }
}

function syncTiles() {
  if (!map || syncingTiles || mapMode.value==='cartographic' || (mapMode.value === 'schematic' && !schematicContext.value) || manifestStatus.value === 'idle' || manifestStatus.value === 'loading') return
  if (tileStatus.value === 'error' || tileLayer) return
  const spec = activeTileSpec.value
  if (manifestStatus.value === 'error' || !spec) {
    tileStatus.value = 'error'
    useRasterFallback()
    return
  }
  const schematic = mapMode.value === 'schematic'
  const key = terrainId.value + ':' + mapMode.value
  tileKey = key
  tileStatus.value = 'loading'
  const layer = L.tileLayer(spec.urlTemplate, {
    pane: 'nativeTilesPane', tileSize: 256, minZoom: spec.minNativeZoom,
    maxZoom: schematic ? 2 : spec.maxDisplayZoom, minNativeZoom: spec.minNativeZoom,
    maxNativeZoom: spec.maxNativeZoom, bounds: bounds(), noWrap: true,
    keepBuffer: 2, opacity: 0, zIndex: 1, updateWhenIdle: true,
  })
  tileLayer = layer
  layer.on('load', () => {
    if (tileLayer !== layer || tileKey !== key || tileStatus.value === 'error') return
    tileStatus.value = 'ready'
    layer.setOpacity(1)
    if (!map || schematic) return
    map.setMaxZoom(satelliteMaxZoom.value)
    if (pendingDetailZoom !== null) {
      map.setZoom(Math.min(pendingDetailZoom, satelliteMaxZoom.value), { animate: false })
      pendingDetailZoom = null
    }
  })
  layer.on('tileerror', () => {
    if (tileLayer !== layer || tileKey !== key || tileStatus.value === 'error') return
    tileStatus.value = 'error'
    // Let Leaflet finish its tile-error bookkeeping before removing this layer.
    queueMicrotask(() => {
      if (tileLayer !== layer || tileKey !== key) return
      tileLayer = undefined
      layer.remove()
      useRasterFallback()
    })
  })
  layer.addTo(map)
}

function refreshMapView() {
  if (!map) return
  const center=map.getCenter();centerCoordinates.value={x:Math.round(Math.max(0,Math.min(terrain.value.size,center.lng))),z:Math.round(Math.max(0,Math.min(terrain.value.size,center.lat)))}
  mapZoom.value = map.getZoom()
  syncTiles()
  refreshVegetation()
  refreshClusters()
  refreshRoadPilot()
  refreshBuildingBounds()
  refreshLootExtents()
  drawReferences()
  drawSeasonal()
  if (overviewMode.value) refreshOverviewCoverage()
  else if (vectorMode.value && !fullDataReady.value) {
    if (mapZoom.value < -3) {
      if(!restorePointOverview())void ensureFullData()
    } else loadViewport()
  }
  if (mapMode.value === 'schematic' && schematicContext.value && tileStatus.value === 'error' && detailStatus.value === 'idle' && mapZoom.value >= Math.log2(1024 / terrain.value.size)) loadDetail()
  if (mapMode.value === 'satellite' && tileStatus.value === 'error' && overlayStatus.value === 'ready' && detailStatus.value === 'idle' && mapZoom.value >= Math.log2(1024 / terrain.value.size)) loadDetail()
  drawSchematicGrid()
  drawObjects()
}

function loadDetail() {
  if (!map || mapMode.value==='cartographic' || (mapMode.value==='schematic'&&!schematicContext.value) || detailStatus.value === 'loading' || detailStatus.value === 'ready') return
  detailStatus.value = 'loading'
  const layer = L.imageOverlay('/maps/detail/' + terrainId.value + '.webp', bounds(), {
    pane: 'nativeTilesPane', className:'terrain-basemap', zIndex:0, opacity: 0, alt: 'Официальная подложка: ' + terrain.value.label
  })
  detailLayer = layer
  layer.on('load', () => {
    if (detailLayer !== layer) return
    detailStatus.value = 'ready'
    overlayStatus.value = 'ready'
    imageLayer?.remove()
    imageLayer = layer
    detailLayer = undefined
    layer.setOpacity(basemapOpacity())
    if (mapMode.value === 'satellite') {
      map?.setMaxZoom(satelliteMaxZoom.value)
      if (pendingDetailZoom !== null) map?.setZoom(Math.min(pendingDetailZoom, satelliteMaxZoom.value), { animate: false })
    }
    if (mapMode.value === 'satellite') pendingDetailZoom = null
    refreshMapView()
  }).on('error', () => {
    if (detailLayer !== layer) return
    detailLayer = undefined
    layer.remove()
    detailStatus.value = 'error'
  }).addTo(map)
}

function loadFullRelief() {
  if (!map || fullReliefLayer || fullReliefReady.value || mapMode.value !== 'relief') return
  const layer = L.imageOverlay('/maps/detail/livonia-relief.webp', bounds(), {
    pane: 'tilePane', opacity: 0, alt: 'Относительный рельеф Ливонии'
  })
  fullReliefLayer = layer
  layer.on('load', () => {
    if (fullReliefLayer !== layer) return
    fullReliefReady.value = true
    reliefStatus.value = 'ready'
    reliefLayer?.remove()
    reliefLayer = layer
    fullReliefLayer = undefined
    layer.setOpacity(1)
    map?.setMaxZoom(satelliteMaxZoom.value)
    if (pendingDetailZoom !== null) map?.setZoom(Math.min(pendingDetailZoom, satelliteMaxZoom.value), { animate: false })
    pendingDetailZoom = null
  }).on('error', () => {
    if (fullReliefLayer !== layer) return
    fullReliefLayer = undefined
    layer.remove()
    if (reliefStatus.value !== 'ready') reliefStatus.value = 'error'
  }).addTo(map)
}

function drawRelief() {
  reliefLayer?.remove()
  fullReliefLayer?.remove()
  reliefLayer = undefined
  fullReliefLayer = undefined
  fullReliefReady.value = false
  if (!map || mapMode.value !== 'relief' || terrainId.value !== 'livonia') return
  reliefStatus.value = 'loading'
  const layer = L.imageOverlay('/maps/detail/livonia-relief-overview.webp', bounds(), {
    pane: 'tilePane', alt: 'Обзор относительного рельефа Ливонии'
  })
  reliefLayer = layer
  layer.on('load', () => { if (reliefLayer === layer) reliefStatus.value = 'ready' })
    .on('error', () => { if (reliefLayer === layer) reliefStatus.value = 'error' })
    .addTo(map)
  if (tileStatus.value === 'error') loadFullRelief()
}

function setMapMode(value: typeof mapMode.value) {
  if (mapMode.value === value || !isMapModeForTerrain(value,terrainId.value)) return
  temporaryIngredientEntry = false
  syncingTiles=true
  resetTiles()
  stopVegetation()
  if(layerOverrideReason.value==='cartographic')clearLayerOverride(false)
  cartographyDismissed.value=false
  mapMode.value=value
  if(isVectorMap.value)maybeCartographicDefault()
  pendingDetailZoom = null
  persistWorkspace()
  if (!map) { syncingTiles = false; return }
  const max = isVectorMap.value ? 2 : satelliteMaxZoom.value
  if (!isVectorMap.value && map.getZoom() > max) pendingDetailZoom = map.getZoom()
  map.setView(map.getCenter(), Math.min(map.getZoom(), max), { animate: false })
  map.setMaxZoom(max)
  if(value==='cartographic'){imageLayer?.remove();detailLayer?.remove();imageLayer=undefined;detailLayer=undefined;detailStatus.value='idle'}
  else if(!imageLayer)loadOverviewImage()
  imageLayer?.setOpacity(basemapOpacity())
  redrawCartographicWater()
  drawRelief()
  syncingTiles = false
  if(value!=='cartographic'&&manifestStatus.value==='idle')loadTileManifest()
  refreshMapView()
}

function focusQuickObject(hit:QuickSearchHit){
  if(!isQuickSearchRegion(terrainId.value)||quickIndex.value?.region!==terrainId.value||!quickSearchActive.value)return
  focusObject(hit.point,hit)
}
function focusObject(point: MapPoint, quick?:QuickSearchHit, nearbyOrigin?:QuickSearchHit) {
  if (!map || !selectionLayer || !inside(point.x, point.z)) return
  // Focus a result without overwriting the user's saved visibility while a temporary filter is active.
  if (!quick && !lootFilterActive.value && !enabledCategories.value.includes(point.category)) enabledCategories.value = [...enabledCategories.value, point.category]
  selectionLayer.clearLayers()
  map.setView([point.z, point.x], Math.max(isVectorMap.value ? 0 : satelliteMaxZoom.value, map.getZoom()), { animate: false })
  L.circleMarker([point.z, point.x], { radius: 9, color: '#f5cb6b', fillOpacity: 0, weight: 3 }).addTo(selectionLayer).bindPopup(popupText(point,quick,nearbyOrigin)).on('click',event=>{if(tool.value==='select'){L.DomEvent.stopPropagation(event);setCoordinates(point.x,point.z)}}).openPopup()
  setCoordinates(point.x, point.z)
  if(window.innerWidth<880){closePanel(false);nextTick(()=>mapElement.value?.focus({preventScroll:true}))}
}

function setCoordinates(x: number, z: number) {
  displayCoordinates.value={x,z};coordinateSelected.value=true
  // Untitled drafts follow the selected map point; a named draft (new or
  // existing) retains its own coordinates until an explicit relocation.
  if (!markerDraftProtected.value && !markerBusy.value) {
    markerX.value = x
    markerZ.value = z
  }
}
function applySelectedMarkerCoordinates() {
  if (markerBusy.value || !markerDraftProtected.value || !coordinateSelected.value) return
  const {x,z}=displayCoordinates.value
  if (inside(x,z)) { markerX.value=x; markerZ.value=z }
}

function onCoordinatePaste(event: ClipboardEvent) {
  // Check only the explicitly pasted text before a single-line HTML input
  // strips line breaks. Never read the clipboard independently.
  const text = event.clipboardData?.getData('text/plain')
  if (text === undefined || isSingleCoordinateLine(text)) return
  event.preventDefault()
  coordinateInput.value = ''
  notice.value = ''
  coordinateError.value = 'Вставьте одну строку точки маршрута или две координаты X и Z.'
}

function goToCoordinates() {
  const point = parseCoordinateInput(coordinateInput.value, terrain.value.size)
  if (!point) {
    notice.value = ''
    if (!coordinateError.value) coordinateError.value = 'Введите две координаты X и Z или одну строку точки маршрута в пределах текущей карты.'
    return
  }
  coordinateError.value = ''
  const {x, z} = point
  setCoordinates(x, z)
  if (map) {
    // Match object search for vector navigation: promote an overview to zoom
    // 0, but keep a more detailed current view for same-scale comparisons.
    // Raster/relief jumps retain their existing native-resolution policy.
    const zoom = isVectorMap.value ? Math.min(map.getMaxZoom(), Math.max(0, map.getZoom())) : satelliteMaxZoom.value
    map.setView([z, x], zoom, { animate: false })
  }
  selectionLayer?.clearLayers()
  if (selectionLayer) L.circleMarker([z, x], { radius: 9, color: '#f5cb6b', fillOpacity: 0, weight: 3 }).addTo(selectionLayer)
  notice.value = 'Координаты найдены.'
  if(window.innerWidth<880){closePanel(false);nextTick(()=>mapElement.value?.focus({preventScroll:true}))}
}

async function copyCoordinates() {
  try {
    await navigator.clipboard.writeText(displayedMapCoordinates.value.x+' '+displayedMapCoordinates.value.z)
    notice.value = 'Координаты скопированы.'
  } catch { notice.value = 'Копирование недоступно. Координаты указаны под картой.' }
}

function cloneRouteWorkspace(value:RouteWorkspace):RouteWorkspace {
  return JSON.parse(JSON.stringify(value)) as RouteWorkspace
}
function adoptRouteWorkspace(value:RouteWorkspace) {
  routeHydrating=true
  try { routeWorkspace.value=value } finally { routeHydrating=false }
}
function adoptRouteDraft(value:RouteDraft) {
  routeHydrating=true
  try { routeWorkspace.value.draft=value } finally { routeHydrating=false }
}
function isRouteSessionCurrent(session:RouteSession) {
  return session===routeSession && session.region===terrainId.value
}
function parseRouteStorage(raw:string|null|undefined,size:number):RouteWorkspace|undefined {
  if(raw===undefined)return undefined
  if(raw!==null) {
    try {
      const parsed=JSON.parse(raw)
      if(!parsed || typeof parsed!=='object' || Array.isArray(parsed) || !Array.isArray(parsed.routes))return undefined
    } catch {return undefined}
  }
  return parseRoutes(raw,size)
}
function makeRouteSession(region:string,size:number,raw:string|null|undefined,base:RouteWorkspace):RouteSession {
  return {region,key:'dayz-map-routes-v1:'+region,size,raw,base:cloneRouteWorkspace(base),tail:Promise.resolve(),revision:0}
}
function setRouteBase(session:RouteSession,raw:string|null|undefined,base:RouteWorkspace) {
  session.raw=raw
  session.base=cloneRouteWorkspace(base)
  routePersistedDraft.value=raw===undefined?undefined:JSON.stringify(base.draft)
}
function markRouteConflict(writeCompleted=false) {
  routeConflict.value=true
  routeWriteState.value='idle'
  notice.value=writeCompleted
    ? 'Запись выполнена, но данные маршрутов уже изменились в другой вкладке. Обновите список.'
    : 'Данные маршрутов изменились в другой вкладке. Обновите список перед записью.'
}
function markRouteUnverified(writeCompleted=false) {
  routeWriteState.value='unverified'
  routeVerificationMessage.value=writeCompleted
    ? 'Запись выполнена, но не удалось проверить текущее состояние хранилища. Обновите список перед следующей записью.'
    : 'Не удалось проверить текущее состояние хранилища. Обновите список перед следующей записью.'
  notice.value=routeVerificationMessage.value
}
function markRouteFailure() {
  routeWriteState.value='failure'
  notice.value='Не удалось сохранить маршруты в браузере.'
}
function routeStorageChanged(event:StorageEvent) {
  const session=routeSession
  if (!session || !isRouteSessionCurrent(session) || (event.key!==null && event.key!==session.key)) return
  try {
    const raw=localStorage.getItem(session.key)
    if (raw!==session.raw && raw!==session.writingRaw) markRouteConflict()
  } catch { markRouteUnverified() }
}
function enqueueRouteWrite(session:RouteSession,task:()=>Promise<void>) {
  session.tail=session.tail.then(async()=>{if(isRouteSessionCurrent(session))await task()}).catch(()=>{
    if(isRouteSessionCurrent(session)) markRouteFailure()
  })
}
async function commitRouteWorkspace(session:RouteSession,proposed:RouteWorkspace):Promise<boolean> {
  const raw=JSON.stringify(proposed)
  session.writingRaw=raw
  const result=await commitMapSnapshot(session.key,session.raw,raw,()=>isRouteSessionCurrent(session))
  session.writingRaw=undefined
  if (!isRouteSessionCurrent(session)) return false
  if (result.status==='saved') {
    // Update the base for the next queued write, not the current editable draft.
    setRouteBase(session,result.raw,proposed)
    try {
      if (localStorage.getItem(session.key)!==session.raw) markRouteConflict(true)
      else if (!routeConflict.value) {
        routeWriteState.value='idle'
        if(notice.value==='Не удалось сохранить маршруты в браузере.')notice.value=''
      }
    } catch { markRouteUnverified(true) }
    return true
  }
  if (result.status==='conflict') markRouteConflict()
  else if (result.status==='failure') markRouteFailure()
  return false
}
function persistRoutes() {
  const session=routeSession
  if (!session || !isRouteSessionCurrent(session) || routeHydrating) return
  const revision=++session.revision
  if (routeWriteBlocked.value) return
  routeWriteState.value='pending'
  enqueueRouteWrite(session,async()=>{
    // Coalesce pending edits. An earlier successful write cannot confirm a
    // later edit: the status is derived from the exact latest draft fingerprint.
    if (revision!==session.revision || routeWriteBlocked.value) return
    const proposed=cloneRouteWorkspace(routeWorkspace.value)
    if (session.raw!==undefined && JSON.stringify(proposed)===JSON.stringify(session.base)) {
      routeWriteState.value='idle'
      return
    }
    await commitRouteWorkspace(session,proposed)
    if (isRouteSessionCurrent(session) && revision!==session.revision && !routeWriteBlocked.value) routeWriteState.value='pending'
  })
}
function runRouteMutation(task:(session:RouteSession)=>Promise<void>,recover=false) {
  const session=routeSession
  if (!session || !isRouteSessionCurrent(session) || routeBusy.value || routeConflict.value || routeWriteState.value==='unverified' || (routeRecoveryPending.value && !recover)) return
  routeBusy.value=true
  enqueueRouteWrite(session,async()=>{
    try {
      if (routeConflict.value || routeWriteState.value==='unverified' || (routeRecoveryPending.value && !recover)) return
      await task(session)
    } finally { if (isRouteSessionCurrent(session)) routeBusy.value=false }
  })
}
function refreshRouteData() {
  const session=routeSession
  if (!session || !isRouteSessionCurrent(session) || routeBusy.value) return
  // Invalidate queued writes before accepting a new base, including A→B→A.
  const current=cloneRouteWorkspace(routeWorkspace.value)
  const next=makeRouteSession(session.region,session.size,session.raw,session.base)
  routeSession=next
  let raw:string|null
  try { raw=localStorage.getItem(next.key) } catch { markRouteUnverified(); return }
  const latest=parseRouteStorage(raw,next.size)
  if(!latest){markRouteUnverified();notice.value='Не удалось прочитать сохранённые маршруты. Данные не изменены.';return}
  const localDirty=routeRecoveryPending.value || routeDirty.value || JSON.stringify(current.draft)!==JSON.stringify(session.base.draft)
  const draft=localDirty?current.draft:latest.draft
  let detached=false
  if (localDirty && draft.id) {
    const old=session.base.routes.find(r=>r.id===draft.id)
    const replacement=latest.routes.find(r=>r.id===draft.id)
    // A changed/deleted ID is now a separate unsaved draft, not an edit that
    // could restore a removed route or overwrite the other tab's edit.
    if (!old || !replacement || JSON.stringify(old)!==JSON.stringify(replacement)) {draft.id=null;detached=true}
  }
  setRouteBase(next,raw,latest)
  adoptRouteWorkspace({routes:latest.routes,draft})
  routeConflict.value=false
  routeRecoveryPending.value=JSON.stringify(draft)!==JSON.stringify(latest.draft)
  routeWriteState.value='idle'
  routeEditIndex.value=null
  routeX.value=0;routeZ.value=0
  drawMeasure()
  notice.value=routeRecoveryPending.value
    ? 'Список маршрутов обновлён. Ваш черновик не перезаписан.'+(detached?' Изменённый или удалённый маршрут можно сохранить отдельно.':'')
    : 'Список маршрутов обновлён из хранилища.'
}
function retryRouteDraft() {
  if (routeConflict.value || routeWriteState.value==='unverified') return
  if (routeRecoveryPending.value && !window.confirm('Сохранить черновик этой вкладки вместо черновика в хранилище? Сохранённые маршруты не изменятся.')) return
  runRouteMutation(async session=>{
    const proposed=cloneRouteWorkspace(routeWorkspace.value)
    if (await commitRouteWorkspace(session,proposed)) {
      routeRecoveryPending.value=false
      if(!routeConflict.value && routeWriteState.value!=='unverified')notice.value='Черновик сохранён.'
    }
  },true)
}
function loadStoredRouteDraft() {
  const session=routeSession
  if (!session || !isRouteSessionCurrent(session) || routeConflict.value || routeBusy.value || routeWriteState.value==='unverified' || !routeRecoveryPending.value) return
  if (!window.confirm('Заменить несохранённый черновик этой вкладки на черновик из хранилища?')) return
  // The other tab may write while the confirmation is displayed, before its
  // storage event reaches this tab. Never discard the local draft in that case.
  try { if(localStorage.getItem(session.key)!==session.raw){markRouteConflict();return} }
  catch {markRouteUnverified();return}
  adoptRouteDraft(cloneRouteWorkspace(session.base).draft)
  routeRecoveryPending.value=false
  routeEditIndex.value=null
  routeWriteState.value='idle'
  drawMeasure()
}
function loadRouteWorkspace() {
  // Retain a blocked or genuinely unsaved local draft while switching worlds.
  const previous=routeSession
  let otherDraftMayHaveChanged=false
  if(previous && routeDirty.value){
    try{otherDraftMayHaveChanged=localStorage.getItem(previous.key)!==previous.raw}catch{otherDraftMayHaveChanged=true}
  }
  if (previous && (otherDraftMayHaveChanged || routeConflict.value || routeRecoveryPending.value || routeWriteState.value!=='idle' || routeBusy.value || routeImport.value || JSON.stringify(routeDraft.value)!==JSON.stringify(previous.base.draft))) {
    routePendingRegions.set(previous.region,{workspace:cloneRouteWorkspace(routeWorkspace.value),raw:previous.raw,base:cloneRouteWorkspace(previous.base),recovery:routeRecoveryPending.value,imported:routeImport.value?JSON.parse(JSON.stringify(routeImport.value)):null})
  }
  const region=terrainId.value,size=terrain.value.size
  const stashed=routePendingRegions.get(region)
  routePendingRegions.delete(region)
  let raw:string|null|undefined
  try { raw=localStorage.getItem('dayz-map-routes-v1:'+region) } catch { raw=undefined }
  const parsed=parseRouteStorage(raw,size)
  if(!parsed){raw=undefined;notice.value='Не удалось прочитать сохранённые маршруты. Данные не изменены.'}
  const latest=parsed??blankRoutes()
  const session=makeRouteSession(region,size,stashed?stashed.raw:raw,stashed?stashed.base:latest)
  routeSession=session
  setRouteBase(session,session.raw,session.base)
  adoptRouteWorkspace(stashed?stashed.workspace:latest)
  routeConflict.value=!!stashed && raw!==undefined && raw!==session.raw
  routeRecoveryPending.value=!!stashed?.recovery
  routeWriteState.value=raw===undefined || (!!stashed && !routeConflict.value && !routeRecoveryPending.value && routePersistedDraft.value!==JSON.stringify(routeDraft.value))?'failure':'idle'
  if(raw===undefined && stashed && stashed.raw!==undefined)markRouteUnverified()
  routeBusy.value=false
  routeImportRequest++
  routeImport.value=stashed?.imported??null
  routeTransferStatus.value=''
}
function stopRouteSession(){routeSession=undefined;routePendingRegions.clear();window.removeEventListener('storage',routeStorageChanged)}

function openRoutePanel(){openPanel('routes')}
function changeTool(value: typeof tool.value) {
  tool.value = value
  drawMeasure()
}
function clearMeasure() {
  if (tool.value === 'route') { if(routeBusy.value)return; routeDraft.value.points = []; routeEditIndex.value = null; persistRoutes() }
  else circlePoints.value = []
  drawMeasure()
}
function appendRoutePoint(x:number, z:number) {
  if(routeBusy.value){notice.value='Дождитесь сохранения маршрутов.';return}
  if (!inside(x,z) || routeDraft.value.points.length >= maxRoutePoints) { notice.value = 'Проверьте координаты; не более 200 точек на маршрут.'; return }
  routeDraft.value.points.push({x,z}); persistRoutes(); drawMeasure()
}
function applySelectedRouteCoordinates() {
  if (routeBusy.value || routeEditIndex.value !== null || !coordinateSelected.value) return
  const {x,z}=displayCoordinates.value
  if (inside(x,z)) { routeX.value=x; routeZ.value=z }
}
function submitRoutePoint() {
  if(routeBusy.value)return
  if (!inside(routeX.value, routeZ.value)) { notice.value = 'Координаты вне карты.'; return }
  if (routeEditIndex.value !== null) {
    routeDraft.value.points[routeEditIndex.value] = {x:routeX.value,z:routeZ.value}
    routeEditIndex.value = null; persistRoutes(); drawMeasure()
  } else appendRoutePoint(routeX.value, routeZ.value)
}
function editRoutePoint(index:number) {
  if(routeBusy.value)return
  const point = routeDraft.value.points[index]
  if (!point) return
  routeX.value = point.x; routeZ.value = point.z; routeEditIndex.value = index
  map?.panTo([point.z,point.x])
}
function reorderRoutePoint(index:number, direction:-1|1) {
  if(routeBusy.value)return
  routeDraft.value.points = moveRoutePoint(routeDraft.value.points,index,direction)
  routeEditIndex.value = null; persistRoutes(); drawMeasure()
}
function removeRoutePoint(index: number) {
  if(routeBusy.value)return
  routeDraft.value.points = routeDraft.value.points.filter((_, position) => position !== index)
  routeEditIndex.value = null; persistRoutes(); drawMeasure()
}
function undoMeasure() {
  if (tool.value === 'route') removeRoutePoint(routeDraft.value.points.length - 1)
  else { circlePoints.value = circlePoints.value.slice(0,-1); drawMeasure() }
}
function saveRoute() {
  runRouteMutation(async session=>{
    const proposed=cloneRouteWorkspace(routeWorkspace.value)
    const draft=proposed.draft
    if (draft.points.length < 2 || !draft.name.trim()) return
    if (!draft.id && proposed.routes.length >= maxSavedRoutes) { notice.value = 'Не более 50 сохранённых маршрутов на регион.'; return }
    const route:SavedRoute={id:draft.id||crypto.randomUUID(),name:draft.name.trim().slice(0,80),points:draft.points.map(p=>({...p}))}
    const i=proposed.routes.findIndex(r=>r.id===route.id)
    if (draft.id && i<0) { markRouteConflict();return }
    if(i>=0)proposed.routes[i]=route
    else proposed.routes.push(route)
    draft.id=route.id; draft.name=route.name
    if (await commitRouteWorkspace(session,proposed)) {
      adoptRouteWorkspace(proposed)
      if(!routeConflict.value && routeWriteState.value!=='unverified')notice.value='Маршрут сохранён.'
    }
  })
}
function confirmDraftReplacement() { return !routeDirty.value || window.confirm('Заменить текущий несохранённый черновик маршрута?') }
function newRoute() {
  if (routeBusy.value || !confirmDraftReplacement()) return
  adoptRouteDraft({id:null,name:'',points:[]})
  routeEditIndex.value = null; persistRoutes(); changeTool('route')
}
function loadRoute(route:SavedRoute) {
  if (routeBusy.value || !confirmDraftReplacement()) return
  adoptRouteDraft({id:route.id,name:route.name,points:route.points.map(p => ({...p}))})
  routeEditIndex.value = null; persistRoutes(); changeTool('route')
  coordinateSelected.value=false
  map?.fitBounds(L.latLngBounds(route.points.map(p=>[p.z,p.x])),{padding:[40,40],animate:false,maxZoom:isVectorMap.value?0:satelliteMaxZoom.value})
  if(window.innerWidth<880){closePanel(false);nextTick(()=>mapElement.value?.focus({preventScroll:true}))}
}
function deleteRoute(id:string) {
  if(routeBusy.value || routeWriteBlocked.value || !window.confirm('Удалить сохранённый маршрут?')) return
  runRouteMutation(async session=>{
    const proposed=cloneRouteWorkspace(routeWorkspace.value)
    proposed.routes=proposed.routes.filter(r=>r.id!==id)
    if(proposed.draft.id===id)proposed.draft.id=null
    if(await commitRouteWorkspace(session,proposed)){adoptRouteWorkspace(proposed);if(!routeConflict.value && routeWriteState.value!=='unverified')notice.value='Маршрут удалён.'}
  })
}
function appendMarkerRoute(mark:PersonalMarker) { appendRoutePoint(mark.x,mark.y); changeTool('route'); openRoutePanel() }
function drawMeasure() {
  measureLayer?.clearLayers()
  if (!measureLayer) return
  const route = routeDraft.value.points.map(p=>L.latLng(p.z,p.x))
  route.forEach((point,index) => L.circleMarker(point,{radius:6,color:'#111',fillColor:'#f5cb6b',fillOpacity:1,interactive:false}).bindTooltip(String(index+1),{permanent:true,direction:'right',offset:[6,0],className:'route-number',interactive:false}).addTo(measureLayer!))
  if (route.length>=2) L.polyline(route,{color:'#f5cb6b',weight:3,interactive:false}).addTo(measureLayer)
  const circle = circlePoints.value
  if (tool.value==='circle') {
    for (const point of circle) L.circleMarker(point,{radius:5,color:'#111',fillColor:'#93d4e4',fillOpacity:1,interactive:false}).addTo(measureLayer)
    if (circle.length>=2) L.circle(circle[0],{radius:measureTotal.value,color:'#93d4e4',fillOpacity:.12,interactive:false}).addTo(measureLayer)
  }
}

function markerWriteProblem(status: 'conflict' | 'failure') {
  markerStorageStatus.value = status
  if (editingMarker.value || markerLabel.value) markerDraftLocked.value = true
  notice.value = status === 'conflict'
    ? 'Метки изменились в другой вкладке. Обновите сохранённые метки; черновик остался в памяти этой вкладки.'
    : 'Не удалось сохранить данные в браузере. Последний сохранённый список не изменён; повторите действие.'
}

function noticeMarkerSuccess(message: string) {
  // A committed write must never be replayed automatically, even if another
  // cooperating tab has already made a subsequent change. The visible list
  // is the snapshot we committed, not a promise that it is still current.
  notice.value = markerStorageStatus.value === 'conflict'
    ? 'Запись выполнена, но сохранённые метки уже изменились в другой вкладке. Обновите список, чтобы проверить результат.'
    : markerStorageStatus.value === 'unverified'
      ? 'Запись выполнена, но не удалось проверить актуальность списка. Обновите сохранённые метки.'
      : message
}

// Existing parsePersonalMap deliberately tolerates legacy and malformed row
// shapes. For the current persisted workspace, reject an unreadable outer
// snapshot rather than treating unknown bytes as an empty writable list.
function readMarkerSnapshot(raw: string | null): PersonalMap {
  if (raw === null) return blankMap()
  const decoded = JSON.parse(raw)
  if (!decoded || typeof decoded !== 'object' || Array.isArray(decoded) || !Array.isArray(decoded.markers)) throw new Error('Unreadable marker snapshot')
  return parsePersonalMap(raw)
}
function markerReadProblem() {
  markerStorageStatus.value = 'unreadable'
  if (editingMarker.value || markerLabel.value) markerDraftLocked.value = true
  notice.value = 'Не удалось прочитать сохранённые метки. Имеющиеся данные не перезаписаны.'
}

function checkMarkerBase(): boolean {
  try {
    if (markerBaseRaw === undefined) { markerReadProblem(); return false }
    if (localStorage.getItem(storageKey()) !== markerBaseRaw) { markerWriteProblem('conflict'); return false }
    return true
  } catch { markerReadProblem(); return false }
}

async function writeMarkerSnapshot(candidate: PersonalMap): Promise<boolean> {
  if (markerBusy.value || markerStorageBlocked.value) return false
  const generation = markerGeneration, key = storageKey()
  const isCurrent = () => generation === markerGeneration && key === storageKey()
  markerBusy.value = true
  try {
    const result = await commitMapSnapshot(key, markerBaseRaw, JSON.stringify(candidate), isCurrent)
    if (!isCurrent()) return false
    if (result.status !== 'saved') {
      if (result.status !== 'cancelled') markerWriteProblem(result.status)
      return false
    }
    markerBaseRaw = result.raw
    personal.value = candidate
    markerStorageStatus.value = 'ready'
    try {
      if (localStorage.getItem(key) !== result.raw) markerStorageStatus.value = 'conflict'
    } catch { markerStorageStatus.value = 'unverified' }
    return true
  } catch {
    if (isCurrent()) markerWriteProblem('failure')
    return false
  } finally {
    if (isCurrent()) markerBusy.value = false
  }
}

function samePersonalMarker(a: PersonalMarker | null, b: PersonalMarker | undefined): boolean {
  return !!a && !!b && a.id === b.id && a.label === b.label && a.x === b.x && a.y === b.y
}

function refreshSavedMarkers() {
  if (markerBusy.value) return
  try {
    const raw = localStorage.getItem(storageKey())
    const latest = readMarkerSnapshot(raw)
    if (editingMarker.value && !samePersonalMarker(markerEditOriginal, latest.markers.find(mark=>mark.id===editingMarker.value))) markerEditConflict.value = true
    markerBaseRaw = raw
    personal.value = latest
    if (markerStorageStatus.value !== 'ready' && (editingMarker.value || markerLabel.value)) markerDraftLocked.value = true
    if (fromId.value && !latest.markers.some(mark=>mark.id===fromId.value)) fromId.value = ''
    if (toId.value && !latest.markers.some(mark=>mark.id===toId.value)) toId.value = ''
    markerStorageStatus.value = 'ready'
    notice.value = 'Список сохранённых меток обновлён. Черновик и ожидающий импорт не изменены.'
    drawMarkers()
  } catch { markerReadProblem() }
}

function onMarkerStorage(event: StorageEvent) {
  if (event.key !== null && event.key !== storageKey()) return
  try {
    if (event.storageArea !== localStorage || markerBaseRaw === undefined) return
    if (localStorage.getItem(storageKey()) !== markerBaseRaw) {
      markerStorageStatus.value = 'conflict'
      if (editingMarker.value || markerLabel.value) markerDraftLocked.value = true
    }
  } catch { markerReadProblem() }
}

// Retain only interrupted/rejected work across an explicit region switch.
// Ordinary untouched edits still follow the existing region-reset behavior.
// This recovery buffer lives in this tab, never in localStorage or a share URL.
function stashMarkerRecovery() {
  const region = markerLoadedRegion
  if (!region || region === terrainId.value) return
  const preserve = markerBusy.value || markerDraftLocked.value || markerStorageStatus.value !== 'ready'
  const draft = preserve && (markerLabel.value || editingMarker.value) ? {
    label:markerLabel.value, x:markerX.value, z:markerZ.value, editId:editingMarker.value,
    original:markerEditOriginal, editConflict:markerEditConflict.value,
  } : null
  const pending = markerPendingImport.value
  const readingFile = markerReadingFile ?? markerRetryFile.value
  if (draft || pending || readingFile) markerRecoveryByRegion.set(region,{draft,pending,readingFile})
  else markerRecoveryByRegion.delete(region)
}

function restoreMarkerRecovery() {
  const recovery = markerRecoveryByRegion.get(terrainId.value)
  if (!recovery) return
  markerRecoveryByRegion.delete(terrainId.value)
  if (recovery.draft) {
    const draft = recovery.draft
    markerLabel.value = draft.label; markerX.value = draft.x; markerZ.value = draft.z
    editingMarker.value = draft.editId; markerEditOriginal = draft.original
    markerEditConflict.value = draft.editConflict || (!!draft.editId && !samePersonalMarker(draft.original,personal.value.markers.find(mark=>mark.id===draft.editId)))
    markerDraftLocked.value = true
  }
  markerPendingImport.value = recovery.pending
  markerRetryFile.value = recovery.readingFile
  notice.value = 'Восстановлен незавершённый черновик или импорт из этой вкладки. Повторите сохранение.'
}

function load() {
  stashMarkerRecovery()
  markerLoadedRegion = terrainId.value
  markerGeneration++
  markerBusy.value = false
  markerBaseRaw = undefined
  markerStorageStatus.value = 'ready'
  markerEditOriginal = null
  markerEditConflict.value = false
  markerDraftLocked.value = false
  markerPendingImport.value = null
  markerRetryFile.value = null
  markerReadingFile = null
  try {
    const raw = localStorage.getItem(storageKey())
    personal.value = readMarkerSnapshot(raw)
    markerBaseRaw = raw
  } catch {
    personal.value = blankMap()
    markerReadProblem()
  }
  try {
    legacyMarkers.value = parsePersonalMap(localStorage.getItem('dayz-native-map-v1:' + terrainId.value)).markers
  } catch {
    legacyMarkers.value = []
  }
  markerLabel.value = ''
  markerX.value = 0
  markerZ.value = 0
  editingMarker.value = null
  restoreMarkerRecovery()
  fromId.value = ''
  toId.value = ''
  search.value = ''
  coordinateInput.value = ''
  coordinateError.value = ''
  displayCoordinates.value={x:0,z:0};coordinateSelected.value=false
  loadRouteWorkspace()
  routeEditIndex.value = null
  routeX.value = 0; routeZ.value = 0
  circlePoints.value = []
  drawMeasure()
}

function fitMap() {
  coordinateSelected.value=false
  map?.fitBounds(bounds(), { padding: [14, 14], animate: false })
}

async function toggleFullscreen() {
  if(expandedMap.value){expandedMap.value=false;await nextTick();map?.invalidateSize();(workspaceFullscreenButton.value??mapElement.value)?.focus({preventScroll:true});return}
  if (fullscreen.value) {
    try { await document.exitFullscreen() } catch { /* leave native mode unchanged */ }
    return
  }
  // iOS Safari does not consistently support fullscreen for arbitrary
  // elements. A fixed viewport map works without that browser API.
  if(window.innerWidth<880)closePanel(false)
  if (canFullscreen.value && window.innerWidth >= 880) {
    try { await mapFrame.value?.requestFullscreen(); return } catch { /* use CSS viewport */ }
  }
  expandedMap.value=true
  await nextTick();map?.invalidateSize();(workspaceFullscreenExit.value??mapElement.value)?.focus({preventScroll:true})
}
function onFullscreenChange(){
 const was=fullscreen.value
 fullscreen.value=document.fullscreenElement===mapFrame.value
 nextTick(()=>{map?.invalidateSize();if(fullscreen.value)(workspaceFullscreenExit.value??mapElement.value)?.focus({preventScroll:true});else if(was)(workspaceFullscreenButton.value??mapElement.value)?.focus({preventScroll:true})})
}
function onMapEscape(event:KeyboardEvent) {
  if(event.key!=='Escape')return
  const insideWorkspace=mapFrame.value?.contains(document.activeElement)||immersive.value
  if(panelOpen.value&&insideWorkspace){event.preventDefault();closePanel();return}
  if(expandedMap.value){event.preventDefault();toggleFullscreen()}
}
function basemapOpacity() {
  return mapMode.value==='satellite'||(mapMode.value==='schematic' && schematicContext.value)?1:0
}
function retryRasterTiles() {
  if (!map) return
  resetTiles()
  if (manifestStatus.value==='error') {
    manifestStatus.value='idle'
    loadTileManifest()
  } else syncTiles()
  if (detailStatus.value==='error') detailStatus.value='idle'
  if (mapMode.value==='schematic' && overlayStatus.value==='error') loadDetail()
}
function retrySchematicContext() { if (mapMode.value==='schematic' && schematicContext.value) retryRasterTiles() }
watch(schematicContext,()=>{
  if (mapMode.value!=='schematic') return
  // Region or mode may have changed while hidden. Restore the actual
  // destination fallback on Show, rather than loading it invisibly.
  if(schematicContext.value&&!imageLayer)loadOverviewImage()
  imageLayer?.setOpacity(basemapOpacity())
  resetTiles()
  refreshMapView()
})

function loadOverviewImage(){
  // Leave already loaded same-region imagery reusable; never start a new
  // destination raster download for a hidden schematic context.
  if(!map||imageLayer||mapMode.value==='cartographic'||(mapMode.value==='schematic'&&!schematicContext.value))return
  overlayStatus.value='loading'
  const layer = L.imageOverlay(terrain.value.basemap, bounds(), { pane: 'nativeTilesPane', className:'terrain-basemap', zIndex:0, alt: 'Карта: ' + terrain.value.label, opacity: basemapOpacity() })
  imageLayer = layer
  layer
    .on('load', () => { if (imageLayer === layer) { overlayStatus.value = 'ready'; refreshMapView() } })
    .on('error', () => { if (imageLayer === layer) { overlayStatus.value = 'error'; if (tileStatus.value === 'error') loadDetail() } })
    .addTo(map)
}

function drawBasemap() {
  if (!map) return
  syncingTiles = true
  resetTiles()
  pendingDetailZoom = null
  imageLayer?.remove()
  detailLayer?.remove()
  detailLayer = undefined
  detailStatus.value = 'idle'
  overlayStatus.value = 'loading'
  map.setMaxZoom(isVectorMap.value ? 2 : satelliteMaxZoom.value)
  imageLayer=undefined
  if(mapMode.value!=='cartographic')loadOverviewImage()
  map.setMaxBounds(bounds().pad(0.35))
  drawRelief()
  redrawCartographicWater()
  fitMap()
  syncingTiles=false
  if(mapMode.value!=='cartographic'&&manifestStatus.value==='idle')loadTileManifest()
  refreshMapView()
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
      .on('click', event => {
        if (tool.value === 'select') {
          L.DomEvent.stopPropagation(event)
          setCoordinates(mark.x,mark.y)
        }
      })
      .addTo(markerLayer)
  }
  if (fromMarker.value && toMarker.value && inside(fromMarker.value.x, fromMarker.value.y) && inside(toMarker.value.x, toMarker.value.y)) {
    L.polyline([[fromMarker.value.y, fromMarker.value.x], [toMarker.value.y, toMarker.value.x]], { color: '#f5cb6b', dashArray: '5 8', interactive: false }).addTo(markerLayer)
  }
}

function canReplaceMarkerDraft() {
  if (markerBusy.value) return false
  if (!editingMarker.value && !markerLabel.value) return true
  notice.value = editingMarker.value
    ? 'Сначала сохраните или отмените редактирование текущей метки.'
    : 'Сначала добавьте метку или сбросьте текущий черновик.'
  return false
}
function resetNewMarkerDraft() {
  if (markerBusy.value || editingMarker.value) return
  markerLabel.value = ''; markerDraftLocked.value = false
  const {x,z}=displayedMapCoordinates.value
  markerX.value=x; markerZ.value=z
}
function reviewLegacyMarker(mark: PersonalMarker) {
  if (!canReplaceMarkerDraft()) return
  markerLabel.value = mark.label
  // Old-grid coordinates are not game-world coordinates. Required empty
  // fields prevent an unintended marker at the initial origin. Choose the
  // selected point explicitly or enter both game coordinates manually.
  markerX.value = ''
  markerZ.value = ''
  notice.value = 'Уточните координаты метки: выберите точку на карте или введите X/Z.'
  markerNameInput.value?.focus()
}

async function addMarker() {
  if (markerBusy.value || markerEditConflict.value || markerStorageBlocked.value) return
  const x = markerX.value, z = markerZ.value
  if (!markerLabel.value || typeof x !== 'number' || typeof z !== 'number' || !inside(x, z)) {
    notice.value = 'Введите название и координаты внутри области.'
    return
  }
  if (!editingMarker.value && personal.value.markers.length >= 1000) {
    notice.value = 'Достигнут предел в 1000 меток для региона.'
    return
  }
  const editing = personal.value.markers.find(m => m.id === editingMarker.value)
  if (editingMarker.value && !samePersonalMarker(markerEditOriginal, editing)) { markerEditConflict.value = true; return }
  const replacement: PersonalMarker = {id:editing?.id??crypto.randomUUID(),label:markerLabel.value.slice(0,80),x,y:z}
  const markers = editing
    ? personal.value.markers.map(mark=>mark.id===editing.id?replacement:mark)
    : [...personal.value.markers,replacement]
  const generation = markerGeneration
  if (!(await writeMarkerSnapshot({...personal.value,markers})) || generation !== markerGeneration) return
  cancelMarkerEdit()
  noticeMarkerSuccess(editing ? 'Метка обновлена.' : 'Метка добавлена.')
}
function editMarker(mark:PersonalMarker) {
  if (markerBusy.value || markerStorageBlocked.value) return
  if (editingMarker.value === mark.id) { markerNameInput.value?.focus(); return }
  if (!canReplaceMarkerDraft()) return
  editingMarker.value = mark.id; markerEditOriginal = {...mark}; markerEditConflict.value = false; markerDraftLocked.value = false
  markerLabel.value = mark.label
  markerX.value = mark.x; markerZ.value = mark.y
  nextTick(() => markerNameInput.value?.focus())
}
function cancelMarkerEdit() {
  if (markerBusy.value) return
  editingMarker.value = null; markerEditOriginal = null; markerEditConflict.value = false; markerLabel.value = ''; markerDraftLocked.value = false
}
function detachMarkerEdit() {
  if (markerBusy.value || !markerEditConflict.value) return
  editingMarker.value = null; markerEditOriginal = null; markerEditConflict.value = false; markerDraftLocked.value = true
  notice.value = 'Черновик готов к добавлению новой отдельной метки.'
}
async function deleteMarker(id: string) {
  if (markerBusy.value || markerStorageBlocked.value || !personal.value.markers.some(mark=>mark.id===id)) return
  const generation = markerGeneration
  if (!(await writeMarkerSnapshot({...personal.value,markers:personal.value.markers.filter(mark=>mark.id!==id)})) || generation !== markerGeneration) return
  if (editingMarker.value === id) cancelMarkerEdit()
  if (fromId.value === id) fromId.value = ''
  if (toId.value === id) toId.value = ''
  noticeMarkerSuccess('Метка удалена.')
}
function focusMarker(mark: PersonalMarker) {
  if (!inside(mark.x, mark.y)) {
    notice.value = 'Метка находится вне области.'
    return
  }
  displayCoordinates.value={x:mark.x,z:mark.y};coordinateSelected.value=true
  if(map)map.setView([mark.y,mark.x],Math.max(map.getZoom(),map.getBoundsZoom(bounds())+2))
  if(window.innerWidth<880){closePanel(false);nextTick(()=>mapElement.value?.focus({preventScroll:true}))}
}

watch(terrainId, () => {
  if (!map) return
  temporaryIngredientEntry = false
  invalidIngredientLink.value = false
  notice.value = ''
  sharedUrl.value = ''
  clearLayerOverride(false)
  baseSpawnLabels.value=false
  stopClusters()
  stopRoadPilot()
  stopLootExtents();baseLootExtents.value=false
  stopVegetation();exactVegetationEnabled.value=false
  clusterTileFailedRegion='';clusterTileFallback.value=false
  stopEstimated()
  stopBuildingBounds()
  stopReferences()
  stopSeasonal()
  enabledReferences.value=[]
  referenceQuery.value=''
  resetItems()
  if (panelTab.value === 'loot' && panelOpen.value) loadItems()
  if (!isMapModeForTerrain(mapMode.value,terrainId.value)) mapMode.value = mapMode.value==='cartographic'?'schematic':'satellite'
  persistWorkspace()
  load()
  maybeCartographicDefault()
  drawBasemap()
  loadEstimated()
  drawMarkers()
  loadData()
})
watch([objectQuery,quickSearchActive,dataStatus],([value,quick,status])=>{
 if(value.length<2)return
 if(quick){if(quickStatus.value==='idle')loadQuickSearch()}
 else if(status==='ready'&&!fullDataReady.value)ensureFullData()
})
watch([filteredMarkers, fromId, toId], drawMarkers)
watch(() => routeDraft.value.name, persistRoutes,{flush:'sync'})
watch(tool, drawObjects)
watch(tool,drawLootExtents)
watch(tool,drawReferences)
watch([tool,seasonalArchive],drawSeasonal)
watch(enabledCategories,drawObjects,{deep:true})
watch(activeLegend,refreshOverviewCoverage)
watch(baseCategories,()=>{if(dataStatus.value!=='ready'||layerOverride.value!==null||(temporaryIngredientEntry&&!ingredientCategoryEdited))return;try{localStorage.setItem('dayz-map-layers:'+terrainId.value,JSON.stringify(baseCategories.value))}catch{/* optional */}},{deep:true})

// Nuxt 4 temporarily uses the prerendered payload route while hydrating,
// then restores the requested query. Read shared state after that restoration.
onNuxtReady(() => {
  restoreWorkspace()
  restoreNaturalPreferences()
  restoreClusters()
  restoreEstimated()
  restoreBuildingBounds()
  restoreSeasonalPreferences()
  seasonalClockTimer=window.setInterval(()=>{seasonalClock.value=new Date()},60_000)
  try{baseRoadPilot.value=localStorage.getItem('dayz-map-road-pilot-v1')==='true'}catch{/* optional */}
  try {
    const savedUsage=localStorage.getItem(usagePreferenceKey)
    if(isPublicUsageLayer(savedUsage))baseUsage.value=savedUsage
  } catch { /* optional preferences */ }
  maybeCartographicDefault(!temporaryIngredientEntry)
  load()
  panelOpen.value = window.innerWidth >= 880
  if (directIngredientClass.value !== null) openPanel('loot')
  window.addEventListener('storage',routeStorageChanged)
  document.addEventListener('fullscreenchange', onFullscreenChange)
  document.addEventListener('keydown',onMapEscape)
  window.addEventListener('storage', onMarkerStorage)
  workspaceReady.value = true
}, { signal: workspaceInitController.signal })

watch([mapElement, workspaceReady], ([element, ready]) => {
  // Nuxt 4 may expose the template ref before onMounted. Wait for both the
  // actual map element and restored shared/local state before constructing it.
  if (!ready || !element || map) return
  canFullscreen.value = Boolean(document.fullscreenEnabled && mapFrame.value?.requestFullscreen)
  map = L.map(element, {
    crs: L.CRS.Simple,
    minZoom: -12,
    maxZoom: isVectorMap.value ? 2 : satelliteMaxZoom.value,
    zoomSnap: 0.25,
    zoomDelta: 0.5,
    attributionControl: false,
  })
  map.createPane('cartographicLandPane').style.zIndex='225'
  const waterPane=map.createPane('cartographicWaterPane');waterPane.style.zIndex='295';waterPane.style.pointerEvents='none'
  waterRenderer=L.canvas({pane:'cartographicWaterPane',padding:.1});waterLayer=L.layerGroup().addTo(map)
  const rasterPane=map.createPane('nativeTilesPane')
  rasterPane.style.zIndex='250';rasterPane.classList.add('terrain-raster-pane')
  map.createPane('gridPane').style.zIndex = '310'
  map.createPane('estimatedPane').style.zIndex = '320'
  map.createPane('naturalPane').style.zIndex = '330'
  const vegetationPane=map.createPane('vegetationPane')
  vegetationPane.style.zIndex='335';vegetationPane.style.pointerEvents='none'
  const cePane=map.createPane('clusterPane')
  cePane.style.zIndex='340';cePane.style.pointerEvents='none'
  clusterRenderer = L.canvas({ pane: 'clusterPane', padding: 0.1 })
  clusterLayer = L.layerGroup().addTo(map)
  const roadPane=map.createPane('roadPilotPane');roadPane.style.zIndex='344';roadPane.style.pointerEvents='none'
  roadPilotRenderer=L.canvas({pane:'roadPilotPane',padding:.1});roadPilotLayer=L.layerGroup().addTo(map)
  const usagePane=map.createPane('ceUsagePane');usagePane.style.zIndex='333';usagePane.style.pointerEvents='none'
  map.createPane('tiersPane').style.zIndex = '350'
  map.createPane('buildingPane').style.zIndex = '365'
  buildingRenderer = L.canvas({ pane: 'buildingPane', padding: 0.1 })
  buildingLayer = L.layerGroup().addTo(map)
  map.createPane('lootExtentPane').style.zIndex='370'
  lootExtentRenderer=L.canvas({pane:'lootExtentPane',padding:.1});lootExtentLayer=L.layerGroup().addTo(map)
  map.createPane('ceOriginPane').style.zIndex='378'
  ceOriginRenderer=L.canvas({pane:'ceOriginPane',padding:.1});ceOriginLayer=L.layerGroup().addTo(map)
  map.createPane('objectsPane').style.zIndex = '390'
  map.createPane('poiPane').style.zIndex = '395'
  map.createPane('seasonalPane').style.zIndex='396'
  seasonalLayer=L.layerGroup().addTo(map)
  map.createPane('referencePane').style.zIndex='397'
  referenceRenderer=L.canvas({pane:'referencePane',padding:.1})
  referenceLayer=L.layerGroup().addTo(map)
  map.createPane('contextLabelPane').style.zIndex='398'
  contextLabelLayer=L.layerGroup().addTo(map)
  objectsRenderer = L.canvas({ pane: 'objectsPane', padding: 0.1 })
  gridLayer = L.layerGroup().addTo(map)
  objectsLayer = L.layerGroup().addTo(map)
  selectionLayer = L.layerGroup().addTo(map)
  measureLayer = L.layerGroup().addTo(map)
  markerLayer = L.layerGroup().addTo(map)
  map.on('moveend zoomend', refreshMapView)
  map.on('resize', refreshRoadPilotViewport)
  L.control.scale({ imperial: false, maxWidth: 140 }).addTo(map)
  map.on('click', event => {
    const x = Math.round(event.latlng.lng)
    const y = Math.round(event.latlng.lat)
    if ((isVectorMap.value || tileStatus.value === 'ready' || (mapMode.value === 'relief' ? reliefStatus.value === 'ready' : overlayStatus.value === 'ready')) && inside(x, y)) {
      setCoordinates(x, y)
      if (tool.value !== 'select') {
        if (tool.value === 'route') appendRoutePoint(x,y)
        else { if (circlePoints.value.length >= 2) circlePoints.value = []; circlePoints.value.push(L.latLng(y,x)); drawMeasure() }
      }
    }
  })
  drawBasemap()
  drawUsageMask()
  if(mapMode.value!=='cartographic')loadTileManifest()
  loadNaturalManifest()
  if (enabledClusters.value.length) loadClusterManifest()
  if(enabledReferences.value.length)loadReferences()
  if(seasonalEnabled.value)loadSeasonal()
  if(spawnLabelsEnabled.value)loadSpawnAnchors()
  loadEstimated()
  restoreSharedView()
  drawMeasure()
  drawMarkers()
  loadData()
  if (typeof ResizeObserver !== 'undefined') {
    observer = new ResizeObserver(() => map?.invalidateSize())
    observer.observe(element)
  }
}, { flush: 'post' })
onBeforeUnmount(() => {
  stopRouteSession()
  workspaceInitController.abort()
  markerGeneration++
  window.removeEventListener('storage', onMarkerStorage)
  activeRequest++
  request?.abort()
  stopViewport()
  vectorManifestRequest?.abort()
  viewportLoader.clear()
  fullRegionCache.clear()
  resetQuickSearch()
  itemRequestId++
  itemRequest?.abort()
  compatibilityRequestId++
  compatibilityRequest?.abort()
  tileManifestRequest?.abort()
  tileManifestRequest = undefined
  naturalRequest?.abort()
  naturalRequest = undefined
  waterRequest?.abort();waterRequest=undefined
  neutralLandLayer?.remove();waterLayer?.clearLayers()
  clusterManifestRequest?.abort()
  clusterManifestRequest = undefined
  stopClusters()
  stopVegetation()
  stopEstimated()
  stopBuildingBounds()
  stopLootExtents();lootExtentCache.clear()
  stopRoadPilot()
  stopUsageMask()
  stopReferences()
  stopSeasonal()
  seasonalDataset=undefined;seasonalBaselineDataset=undefined
  if(seasonalClockTimer!==undefined)window.clearInterval(seasonalClockTimer)
  spawnAnchorRequest?.abort()
  referenceCache.clear()
  buildingCache.clear()
  summaryCache.clear()
  detailCache.clear()
  if (tileManifestTimer !== undefined) window.clearTimeout(tileManifestTimer)
  document.removeEventListener('fullscreenchange', onFullscreenChange)
  document.removeEventListener('keydown',onMapEscape)
  observer?.disconnect()
  if (objectDrawFrame !== undefined) cancelAnimationFrame(objectDrawFrame)
  objectDrawFrame = undefined
  map?.remove()
  map = undefined
  imageLayer = undefined
  detailLayer = undefined
  reliefLayer = undefined
  fullReliefLayer = undefined
  tileLayer = undefined
  naturalLayers.clear()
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
.map-frame.expanded-map { position:fixed; inset:0; z-index:9999; background:#171d17; display:flex; flex-direction:column; border:0; border-radius:0; padding:env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left); }
.map-frame.expanded-map .map-stage { flex:1; min-height:0; }
.map-frame.expanded-map .native-map { height:100%; min-height:0; }
.map-frame.expanded-map .map-caption { max-height:72px; overflow:auto; }
.map-frame.expanded-map .map-legend { display:none; }
.map-expand-inline { display:none; }
.map-frame.expanded-map .map-expand-inline, .map-frame:fullscreen .map-expand-inline { display:block; }
.map-frame:fullscreen { display: flex; flex-direction: column; border: 0; border-radius: 0; }
.map-frame:fullscreen .map-stage { flex: 1; min-height: 0; }
.map-frame:fullscreen .native-map { height: 100%; min-height: 0; }
.close-fullscreen { position: absolute; z-index: 2; top: .65rem; right: .65rem; }
.map-stage { position: relative; overflow: hidden; }
.map-message { position: absolute; inset: 0; z-index: 1; background: #262f22; display: flex; flex-flow: column wrap; align-content: center; align-items: center; justify-content: center; gap: .65rem; text-align: center; padding: 1rem; }
.map-caption .axis-caption { display:block;margin-top:.18rem;font-size:.7rem;line-height:1.35;color:#e3d8b8; }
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
.marker-list li { display: grid; grid-template-columns: minmax(0,1fr) auto; gap: .35rem; }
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
.field-map .resolution-note button[aria-pressed=true] { color:#172019; }
.resolution-note .schematic-fallback-status { flex-basis:100%; min-width:0; overflow-wrap:break-word; }

.map-legend { margin-top:.4rem; border-top:1px solid #49533f; padding-top:.35rem; }
.map-legend summary { cursor:pointer; padding:.25rem 0; color:#d5dfc4; }
.map-legend ul { display:flex; flex-wrap:wrap; gap:.3rem .6rem; padding:.35rem 0; }
.map-legend li { display:flex; gap:.3rem; align-items:center; }
.poi-legend-icon { display:inline-flex; width:24px; height:24px; flex:0 0 24px; align-items:center; justify-content:center; border:1px solid #151b15; }
.poi-legend-icon img { width:16px; height:16px; }
.poi-shape-round { border-radius:50%; }
.poi-shape-square { border-radius:4px; }
.poi-shape-event { border-radius:7px; border-style:double; }
.field-map :deep(.seasonal-map-icon) { display:flex;align-items:center;justify-content:center;box-sizing:border-box;font-size:15px;line-height:1;border:2px solid #25372a;border-radius:6px;box-shadow:0 1px 3px #000b;text-align:center; }
.field-map :deep(.seasonal-tree-icon) { background:#90c37e; }
.field-map :deep(.seasonal-sleigh-icon) { background:#e8c99a; }
.field-map :deep(.seasonal-baseline-icon) { background:#e5e8de;border-style:dashed; }
.field-map :deep(.seasonal-map-icon:focus) { outline:2px solid #f5cb6b;outline-offset:2px; }
.field-map :deep(.dayz-poi-icon) { background:none; border:none; }
.field-map :deep(.poi-badge) { display:flex; width:100%; height:100%; box-sizing:border-box; align-items:center; justify-content:center; gap:3px; border:2px solid #172019; box-shadow:0 1px 3px #000b; color:#151b15; font-size:11px; font-weight:800; letter-spacing:-.02em; }
.field-map :deep(.poi-badge.poi-shape-round) { border-radius:50%; }
.field-map :deep(.poi-badge.poi-shape-square) { border-radius:5px; }
.field-map :deep(.poi-badge.poi-shape-event) { border-radius:8px; border-style:double; }
.field-map :deep(.poi-badge.poi-cluster) { border-radius:999px; }
.field-map :deep(.poi-badge img) { width:15px; height:15px; max-width:15px !important; flex-shrink:0; }
.field-map :deep(.poi-cluster strong) { font-variant-numeric:tabular-nums; white-space:nowrap; }
.field-map :deep(.dayz-poi-icon:focus .poi-badge) { outline:2px solid #f5cb6b; outline-offset:2px; }
.map-stage.schematic-map .native-map { background: #19221c; }
.map-stage.cartographic-map .native-map { background:#c7cbc7;color:#303a37; }
.map-stage.cartographic-map :deep(.terrain-raster-pane){display:none;}
.map-stage.cartographic-map :deep(.dayz-poi-compact .poi-badge){border:1px solid #495752;box-shadow:0 1px 2px #17251a40;font-size:9px;gap:1px;line-height:1;}
.map-stage.cartographic-map :deep(.dayz-poi-compact .poi-badge img){width:10px;height:10px;max-width:10px!important;}
.map-stage.cartographic-map :deep(.context-place-label){background:#f8f6eced;color:#343e3b;border-color:#a6a69a;box-shadow:0 1px 2px #29372a25;font-weight:650;}
.map-stage.cartographic-map :deep(.context-reference-label){color:#386568;border-color:#a8babc;}
.map-stage.cartographic-map :deep(.leaflet-control-scale-line){background:#f3f1e4dc;color:#283936;border-color:#66766d;}
.map-stage.cartographic-map :deep(.natural-mask-sea){filter:grayscale(.45) saturate(.55);}
.map-stage.cartographic-map :deep(.natural-mask-fresh-water){filter:grayscale(.15) saturate(.8);}

.map-stage.schematic-map :deep(.terrain-raster-pane) { opacity:.78; filter:brightness(.76) saturate(.83); }
.field-map :deep(.context-place-icon) { background:none;border:none; }
.field-map :deep(.context-place-label) { display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;box-sizing:border-box;width:100%;height:100%;padding:3px 6px;border:1px solid #9fa987;border-radius:4px;background:#1a2b22e8;color:#f8efd5;font-size:11px;font-weight:650;line-height:15px;text-align:center;box-shadow:0 1px 3px #000b; }
.field-map :deep(.context-reference-label) { border-color:#7bbeb1;color:#c1efe2; }
.field-map :deep(.object-text-label) { background: #1d271f; border: 1px solid #718564; color: #e8eadf; box-shadow: none; font-size: 11px; font-weight: 500; padding: 2px 4px; pointer-events: none; }
.field-map :deep(.object-text-label:before) { display: none; }


.loot-extent-legend-sample {display:inline-block;vertical-align:middle;width:16px;height:12px;border:1px dashed #80766a;background:#a29a8d44;}
.field-map.neutral-view .building-legend-sample {border-color:#566e86;background:#566e8612;}
.building-legend-sample { display:inline-block; flex:0 0 16px; width:16px; height:12px; border:1.5px dashed #f5cb6b; background:#f5cb6b16; }
.estimated-gradient { max-width: 220px; height:12px; background:linear-gradient(90deg,#658064,#a6a972,#d8c99c); border:1px solid #d5dfc4; }
.estimated-labels { max-width:220px; display:flex; justify-content:space-between; margin:.2rem 0; }
.natural-panel a { color:#f5cb6b; text-decoration:underline; }
.natural-panel { border-bottom:1px solid #49533f; padding-bottom:.5rem; }
.natural-panel .category-row { border-bottom:0; }
.loot-filter-banner { display:flex; flex-wrap:wrap; align-items:center; gap:.5rem; border:1px solid #9c9b6b; border-radius:.4rem; padding:.45rem; color:#f5cb6b; font-size:.8rem; margin-top:.4rem; }
.item-card { background:#273027; padding:.65rem; border:1px solid #55634b; border-radius:.5rem; display:grid; gap:.5rem; min-width:0; overflow-wrap:anywhere; }
.item-card h4 { font-size:.92rem; font-weight:650; }
.ce-craft-link { display:flex; flex-wrap:wrap; align-items:center; gap:.3rem; min-height:44px; padding:.45rem .6rem; color:#e8eadf; background:#283226; border:1px solid #788766; border-radius:.4rem; font-weight:650; text-decoration:underline; text-underline-offset:.18em; }
.ce-craft-link span { font-size:.75rem; font-weight:400; }
.ce-craft-link:focus-visible { outline:2px solid #e8eadf; outline-offset:2px; }
.item-details { display:grid; grid-template-columns:minmax(0, 2fr) minmax(0,3fr); gap:.25rem .4rem; font-size:.8rem; }
.item-details dt { color:#b8c0ab; }
.item-details dd { color:#e8eadf; }
.candidate-categories { display:grid; gap:.25rem; font-size:.8rem; }
.candidate-categories li { display:flex; align-items:center; gap:.45rem; }
.share-box { display:flex; flex-wrap:wrap; gap:.5rem; align-items:flex-end; padding:.45rem 0; }
.share-box label { flex:1; min-width:0; }
.marker-transfer { border-top: 1px solid #49533f; padding-top:.7rem; }
.route-edit-list { display:grid; gap:.3rem; max-height:18rem; overflow:auto; }
.route-edit-list li { display:grid; gap:.25rem; padding:.3rem 0; border-bottom:1px solid #49533f; }
.field-map :deep(.route-number) { background:#25291e;color:#ffe299;border:1px solid #c8a44e;font-weight:700; }
.route-points { flex-basis:100%; }
.route-points summary { cursor:pointer; padding:.25rem; }
.route-points ol { max-height: 7rem; overflow: auto; display:grid; gap:.3rem; }
.route-points li { display:grid; grid-template-columns:minmax(0,1fr) auto; align-items:center; gap:.4rem; }
.route-point-description { display:grid; gap:.15rem; min-width:0; overflow-wrap:anywhere; }
.route-leg { font-variant-numeric:tabular-nums; }
.route-text-preview { min-width:0; border-top:1px solid #49533f; padding-top:.55rem; }
.route-text-preview summary { cursor:pointer; padding:.45rem 0; color:#f5cb6b; }
.route-text-preview textarea { display:block; width:100%; min-width:0; max-width:100%; padding:.45rem .6rem; color:#e8eadf; background:#171d17; border:1px solid #626c51; border-radius:.4rem; resize:vertical; font-size:16px; line-height:1.4; overflow-wrap:anywhere; }
.route-text-preview textarea:focus-visible, .route-text-preview summary:focus-visible { outline:2px solid #f5cb6b; outline-offset:2px; }
.field-map .route-copy-button { margin-top:.5rem; max-width:100%; white-space:normal; }

.field-map .route-points button { min-height:32px; min-width:32px; padding:.2rem; }
.field-map :deep(.popup-ce-flags) { margin-top:.4rem; border-top:1px solid #b5c29a; padding-top:.35rem; font-size:.75rem; }
.field-map :deep(.popup-ce-flags small) { display:block; margin-top:.25rem; }
.field-map :deep(.popup-action) { display:block; margin-top:.4rem; border: 1px solid #626c51; border-radius:.35rem; padding:.45rem .6rem; color:#f0f3e7; background:#272e23; cursor:pointer; }
.field-map :deep(.popup-nearby-note) { margin-top:.4rem; font-size:.75rem; line-height:1.35; }
.field-map :deep(.popup-nearby-action) { min-height:44px; width:100%; text-align:left; }

.marker-panel { scroll-margin-top: 90px; }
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
.search-scope { display:grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap:.35rem; }
.search-scope button { min-width:0; overflow-wrap:anywhere; }
.quick-result-groups { display:grid; gap:.65rem; }
.quick-empty { display:grid; gap:.35rem; }
.quick-empty button { min-height:44px; overflow-wrap:anywhere; }
.quick-result-groups h4 { font-size:.8rem; color:#d5ddbf; margin:0; overflow-wrap:anywhere; }
@media (min-width: 880px) {
  .map-grid:not(.panel-closed) { grid-template-columns: minmax(0,1fr) minmax(260px,310px); }
  .marker-panel { max-height: calc(100dvh - 170px); min-height: 440px; overflow-y: auto; align-self: start; }
}
@media (max-width: 879px) {
  .field-map { padding: .45rem; }
  .field-heading h1 { font-size:1.15rem; }
  .field-heading .eyebrow, .field-heading .status-chip, .field-alert { display:none; }
  .field-controls { grid-template-columns:repeat(3,minmax(0,1fr)); gap:.3rem; margin-top:.4rem; }
  .field-controls > label { grid-column:1/-1; display:flex; align-items:center; gap:.45rem; }
  .field-controls > label select { flex:1; }
  .field-controls .map-mode { grid-column:1/-1; flex-wrap:nowrap; }
  .field-map .field-controls button { font-size:.75rem; padding:.25rem .25rem; min-height:44px; }
  .field-map .resolution-note { font-size:.72rem; gap:.3rem; padding-top:.35rem; }
  .field-map .resolution-note:has(button[aria-pressed]) { display:grid; grid-template-columns:minmax(0,1fr) auto; align-items:center; }
  .field-map .resolution-note .schematic-fallback-status { grid-column:1/-1; }
  .field-map .resolution-note button { font-size:.72rem; padding:.25rem .4rem; }
  .map-grid { margin-top:.45rem; }
  .map-tools { padding:.3rem; gap:.3rem; }
  .map-tools .tool-group { flex:1 1 auto; min-width:0; }
  .field-map .map-tools button { font-size:.78rem; min-height:44px; padding:.25rem .4rem; }
  .map-frame.expanded-map .map-expand-inline { display:block; }
  .native-map { height: max(380px, 64dvh); }
  .marker-panel { grid-row: 2; }
}


/* Map-first workspace: no page scrolling on /map. Keep all auxiliary panels
   inside the same fullscreen target and only their content independently scrollable. */
.field-map{height:100%;min-height:0;max-height:100%;display:flex;flex-direction:column;gap:4px;padding:.35rem;border-radius:.65rem;overflow:hidden;}
.workspace-header{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px .55rem;align-items:center;flex-shrink:0;}
.field-heading{align-items:center;justify-content:flex-start;gap:.45rem;min-width:0;}
.field-heading h1{font-size:1.04rem;line-height:1.2;white-space:nowrap;}
.workspace-region-chip{font-size:.72rem;color:#c5cfac;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.workspace-actions{display:flex;gap:4px;align-items:center;justify-content:flex-end;min-width:0;}
.field-map .icon-action{display:inline-flex;align-items:center;justify-content:center;gap:4px;min-width:44px;min-height:44px;padding:4px 8px;white-space:nowrap;line-height:1.1;}
.field-map .icon-action svg{width:18px;height:18px;flex-shrink:0;}
.field-controls{grid-column:1/-1;display:grid;grid-template-columns:minmax(160px,250px) minmax(0,1fr);align-items:end;gap:5px;margin:0;}
.field-controls .region-control{display:flex;align-items:center;gap:6px;min-width:0;}
.field-controls .region-control select{flex:1;min-width:0;}
.field-controls .map-mode{display:flex;flex-wrap:nowrap;gap:4px;min-width:0;}
.field-controls .map-mode button{flex:1 1 0;min-width:0;white-space:normal;}
.field-controls .map-mode-select{display:none;}
.map-grid{position:relative;flex:1;min-height:0;height:auto;margin:0;gap:6px;grid-template-columns:minmax(0,1fr);align-items:stretch;}
.map-grid:not(.panel-closed){grid-template-columns:minmax(0,1fr) minmax(300px,350px);}
.map-grid.expanded-map{position:fixed;inset:0;z-index:9999;background:#171d17;padding:env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left);height:auto;}
.map-grid:fullscreen{height:100%;width:100%;background:#171d17;gap:5px;}
.map-frame{position:relative;display:flex;flex-direction:column;min-height:0;min-width:0;overflow:hidden;}
.map-stage{flex:1;min-height:0;}
.native-map{height:100%!important;min-height:0!important;width:100%;}
.map-tools{flex-shrink:0;padding:3px;gap:4px;align-items:center;flex-wrap:wrap;}
.panel-quick-tools,.tool-group{display:flex;gap:4px;align-items:center;}
.panel-quick-tools button,.tool-group button{flex:1 1 auto;}
.map-tools .icon-action{min-height:38px;min-width:38px;padding:4px 7px;font-size:.78rem;}
.map-tools .icon-action svg{width:16px;height:16px;}
.map-tools .layer-count{color:#d8dfc1;font-size:.65rem;background:#3f4a38;border-radius:20px;padding:1px 5px;}
.map-tools button[aria-expanded=true]{border-color:#c3cc91;background:#3d4d34;color:#f5f4df;}
.map-grid .map-expand-inline{display:none;}
.map-grid.expanded-map .map-expand-inline,.map-grid:fullscreen .map-expand-inline{display:inline-flex;}
.workspace-banner{display:flex;gap:6px;align-items:center;justify-content:space-between;flex-shrink:0;padding:4px 7px;margin:0;background:#252b20;border-bottom:1px solid #57624d;color:#f5cb6b;font-size:.72rem;line-height:1.2;}
.workspace-banner button{min-height:32px;padding:3px 6px;font-size:.7rem;white-space:nowrap;}
.measure-toolbar{flex-shrink:0;max-height:110px;overflow:auto;padding:3px 6px;}
.map-caption{flex-shrink:0;display:grid;gap:2px;padding:3px 6px;min-width:0;font-size:.72rem;}
.coordinate-strip{display:flex;align-items:center;gap:4px;min-width:0;}
.coordinate-value{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-variant-numeric:tabular-nums;}
.coordinate-value strong{color:#dce4c7;margin-right:2px;}
.map-scale{font-size:.65rem;color:#d0d5c1;white-space:nowrap;}
.field-map .coordinate-strip .icon-action{min-width:38px;min-height:38px;padding:3px;margin:0;}
.field-map .coordinate-strip .icon-action svg{width:16px;height:16px;}
.source-strip{display:flex;align-items:center;gap:5px;flex-wrap:wrap;font-size:.61rem;line-height:1.18;color:#b8c0ab;}
.source-strip a{display:inline;margin:0;white-space:nowrap;}
.map-toast{position:absolute;left:8px;right:8px;bottom:76px;display:flex;align-items:center;justify-content:space-between;gap:6px;z-index:3;max-width:560px;padding:6px 8px;background:#1f281fe8;border:1px solid #71815d;border-radius:6px;color:#f5e8b3;font-size:.75rem;line-height:1.2;box-shadow:0 2px 6px #0005;}
.field-map .map-toast button{display:inline-flex;align-items:center;justify-content:center;min-height:32px;min-width:32px;padding:3px;}
.map-toast svg{width:16px;height:16px;}
.road-pilot-sample{display:inline-block;width:20px;flex:0 0 20px;height:0;border-top:2px dashed #c89553;vertical-align:middle;}
.layer-details summary{cursor:pointer;color:#e4e9d8;font-weight:650;padding:7px 0;}
.marker-panel{display:flex;flex-direction:column;gap:0;max-height:none;min-height:0;height:100%;align-self:stretch;padding:0;overflow:hidden;position:relative;z-index:5;}
.panel-header{display:flex;align-items:center;justify-content:space-between;gap:5px;flex-shrink:0;border-bottom:1px solid #49533f;padding:4px 7px;min-height:42px;}
.panel-header strong{font-size:.94rem;line-height:1.15;}
.panel-header-actions{display:flex;gap:4px;align-items:center;}
.field-map .panel-header .icon-action{min-width:36px;min-height:36px;padding:3px;}
.field-map .panel-header .icon-action svg{width:17px;height:17px;}
.field-map .panel-header .sheet-size{display:none;}
.panel-tabs{flex-shrink:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:4px;padding:5px 6px;border-bottom:1px solid #49533f;}
.field-map .panel-tabs button{min-height:35px;font-size:.76rem;padding:3px 5px;}
.panel-notice{display:flex;align-items:center;justify-content:space-between;gap:4px;padding:4px 7px;background:#293226;color:#f5e8b3;font-size:.73rem;line-height:1.2;flex-shrink:0;max-height:72px;overflow:auto;}
.field-map .panel-notice .icon-action{min-width:32px;min-height:32px;padding:3px;}
.panel-content{flex:1;min-height:0;padding:8px;overflow-y:auto;overflow-x:hidden;overscroll-behavior:contain;touch-action:pan-y;scrollbar-color:#58694b #20271d;}
.panel-content .object-results,.panel-content .category-list{max-height:none;overflow:visible;}
.search-panel .marker-form{border-top:1px solid #49533f;padding-top:.6rem;}
.search-panel .field-note{margin:.25rem 0;}
.info-panel .map-legend{margin-top:0;}
.info-panel .axis-caption{display:block;color:#e3d8b8;font-size:.76rem;}
.info-panel a{color:#f5cb6b;text-decoration:underline;}
.info-panel .share-box label{flex:1 1 100%;}
@media (min-width:880px){
 .workspace-header{grid-template-columns:auto minmax(0,1fr) auto;}
 .field-heading{grid-column:1;grid-row:1;}
 .workspace-actions{grid-column:3;grid-row:1;}
 .field-controls{grid-column:2;grid-row:1;grid-template-columns:minmax(140px,200px) minmax(0,1fr);}
 .field-controls .region-control span{display:none;}
 .field-controls .map-mode button{padding:4px 8px;font-size:.8rem;}
 .field-controls .map-mode button,.field-controls select{min-height:42px;}
 .panel-tabs{grid-template-columns:repeat(3,minmax(0,1fr));}
}
@media (max-width:879px){
 .field-map{padding:3px;border-radius:0;border:0;gap:3px;}
 .workspace-region-chip{display:none;}
 .field-heading h1{font-size:.98rem;}
 .workspace-actions{gap:3px;}
 .workspace-actions .icon-action{min-width:42px;min-height:42px;padding:4px;}
 .workspace-actions .icon-action span{display:none;}
 .field-controls{grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:4px;}
 .field-controls .region-control,.field-controls .map-mode-select{grid-column:auto;display:flex;align-items:center;min-width:0;gap:4px;}
 .field-controls .region-control span,.field-controls .map-mode-select span{display:none;}
 .field-controls .map-mode{display:none;}
 .field-controls select{min-height:42px;font-size:.83rem;padding:4px 7px;}
 .map-grid,.map-grid:not(.panel-closed){grid-template-columns:minmax(0,1fr);gap:0;}
 .map-frame{border-radius:0;}
 .map-tools{gap:3px;flex-wrap:wrap;}
 .panel-quick-tools,.tool-group{gap:3px;flex:1 1 auto;}
 .field-map .map-tools .icon-action{min-height:44px;min-width:38px;padding:3px 5px;font-size:.71rem;}
 .map-tools .icon-action svg{width:15px;height:15px;}
 .map-tools .layer-count{display:none;}
 .map-grid.expanded-map .map-tools .icon-action span{display:none;}
 .map-grid.expanded-map .map-tools .tool-group,.map-grid.expanded-map .map-tools .panel-quick-tools{flex:1;}
 .map-grid.expanded-map .map-tools .icon-action{min-height:44px;}
 .marker-panel{position:absolute;grid-area:auto;left:0;right:0;bottom:0;height:min(46dvh,100%);max-height:100%;border-radius:.7rem .7rem 0 0;box-shadow:0 -4px 16px #0008;}
 .marker-panel.sheet-expanded{height:min(72dvh,100%);}
 .field-map .panel-header .sheet-size{display:inline-flex;}
 .panel-tabs{grid-template-columns:repeat(3,minmax(0,1fr));}
 .field-map .panel-tabs button{min-height:40px;}
 .source-strip{font-size:.59rem;gap:3px;}
 .map-toast{bottom:62px;}
}
@media (min-width:480px) and (max-width:879px) and (max-height:480px){
 .workspace-header{grid-template-columns:minmax(0,1fr) auto;}
 .workspace-header .field-heading{display:none;}
 .workspace-header .field-controls{grid-column:1;grid-row:1;}
 .workspace-header .workspace-actions{grid-column:2;grid-row:1;}
 .marker-panel{left:auto;right:0;top:0;bottom:0;width:min(320px,52%);height:100%;border-radius:.6rem 0 0 .6rem;}
 .marker-panel.sheet-expanded{width:min(420px,72%);height:100%;}
}
@media (max-width:359px){
 .map-tools .icon-action span{display:none;}
 .map-tools .icon-action svg{width:18px;height:18px;}
 .map-tools .tool-group,.map-tools .panel-quick-tools{flex:1;}
 .coordinate-value{font-size:.66rem;}
 .map-scale{font-size:.58rem;}
 .field-map .coordinate-strip .icon-action{min-width:36px;}
}
</style>
