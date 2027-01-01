"""Synthetic mobile regression for independent selected point and marker draft."""
import json
import os
import tempfile
import re
from urllib.parse import parse_qs,urlparse
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
ARGS=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']
PROXY={'server':os.environ['HTTPS_PROXY']} if BASE.startswith('https') and 'HTTPS_PROXY' in os.environ else None
URL=BASE+'/map?region=chernarus&mode=cartographic&x=13575&z=6480&zoom=0&layers=poi%3Awater%2Cpoi%3Avehicles'
KEY='dayz-native-map-v2:chernarus'
LEGACY='dayz-native-map-v1:chernarus'
ORIGINAL=dict(id='qa-edit',label='QA edit',x=13544.2,y=6478.3)
OTHER=dict(id='qa-other',label='QA other',x=13465.2,y=6090.4)
OLD=dict(id='qa-legacy',label='QA legacy',x=100,y=200)
ANCHOR=(13481.7,6116.1)
PUMP=(13391.9,6276.5)
FUEL=(13369.9,6611.6)
DRAFT=(13539.83,6479.27)
RENAME='QA rename'
POPUP='.leaflet-popup-content'

def seed(ctx):
    state={KEY:json.dumps(dict(extent=dict(width=15360,height=15360),markers=[ORIGINAL,OTHER])),LEGACY:json.dumps(dict(extent=dict(width=10000,height=10000),markers=[OLD]))}
    ctx.add_init_script('Object.entries('+json.dumps(state)+').forEach(([k,v])=>{if(!localStorage.getItem(k))localStorage.setItem(k,v)})')
    ctx.grant_permissions(['clipboard-read','clipboard-write'],origin=BASE)

def panel(page,name):
    tab=page.locator('#map-panel .panel-tabs').get_by_role('button',name=name,exact=True)
    if not tab.is_visible():
        page.get_by_role('button',name='Поиск на карте',exact=True).click()
    tab.click()
    expect(tab).to_have_attribute('aria-pressed','true')

def close_panel(page):
    close=page.get_by_role('button',name='Закрыть панель карты',exact=True)
    if close.is_visible():close.click()

def form(page):
    return page.locator('.personal-panel .marker-form:visible')

def coords(page,point):
    expect(page.locator('.coordinate-value')).to_contain_text(f'X {point[0]} · Z {point[1]}')

def fields(page,name,point):
    marker=form(page)
    expect(marker.get_by_label('Название')).to_have_value(name)
    expect(marker.get_by_label('X',exact=True)).to_have_value(str(point[0]))
    expect(marker.get_by_label('Z',exact=True)).to_have_value(str(point[1]))
    return marker

def storage(page,key=KEY):
    return page.evaluate('key=>localStorage.getItem(key)',key)

def marks(page):
    return json.loads(storage(page))['markers']

def edit(page):
    panel(page,'Метки')
    page.get_by_role('button',name='Изменить '+ORIGINAL['label'],exact=True).click()
    f=form(page)
    f.get_by_label('Название').fill(RENAME)
    f.get_by_label('X',exact=True).fill(str(DRAFT[0]))
    f.get_by_label('Z',exact=True).fill(str(DRAFT[1]))

def select_anchor(page):
    panel(page,'Поиск')
    page.get_by_role('button',name='Быстрый поиск',exact=True).click()
    page.locator('.search-panel input[type=search]').first.fill('Солнечный')
    hit=page.locator('[data-search-group="area"] .marker-focus').first
    expect(hit).to_contain_text('X 13481.7 · Z 6116.1',timeout=30000)
    hit.click()
    expect(page.locator(POPUP)).to_have_count(1,timeout=30000)
    expect(page.locator(POPUP)).to_contain_text('X 13481.7 · Z 6116.1',timeout=30000)
    return page.locator(POPUP)

def open_map(page):
    page.goto(URL,wait_until='domcontentloaded',timeout=90000)
    expect(page.locator('.coordinate-value')).to_contain_text('13575',timeout=90000)
    expect(page.locator('.map-scale')).to_have_text('1 м/px',timeout=30000)

def baseline(page,w,h):
    open_map(page);edit(page);popup=select_anchor(page)
    coords(page,(13482,6116))
    close_panel(page)
    page.get_by_role('button',name='Копировать X/Z',exact=True).click()
    assert page.evaluate('navigator.clipboard.readText()')=='13482 6116'
    panel(page,'Метки')
    f=fields(page,RENAME,(13482,6116))
    f.get_by_role('button',name='Сохранить метку',exact=True).click()
    assert marks(page)==[dict(id=ORIGINAL['id'],label=RENAME,x=13482,y=6116),OTHER],marks(page)
    page.get_by_role('button',name='Изменить '+RENAME,exact=True).click()
    f=form(page);f.get_by_label('Название').fill('QA unsaved second edit')
    popup=select_anchor(page)
    popup.get_by_role('button',name='Создать метку здесь',exact=True).click()
    f=fields(page,'Солнечный',(13482,6116))
    f.get_by_role('button',name='Сохранить метку',exact=True).click()
    assert marks(page)[0]==dict(id=ORIGINAL['id'],label='Солнечный',x=13482,y=6116)
    print(f'{w}x{h} BASELINE #16: quick source readout/copy rounded; browsing changed active edit coordinates; create-here overwrote original marker ID',flush=True)

def close_popup(page):
    close=page.locator('.leaflet-popup-close-button')
    if close.count():
        close.last.click()
        expect(page.locator(POPUP)).to_have_count(0,timeout=30000)

def copy_exact(page,point):
    close_panel(page)
    page.get_by_role('button',name='Копировать X/Z',exact=True).click()
    # Clipboard write resolves asynchronously.
    page.wait_for_function("(value)=>navigator.clipboard.readText().then(s=>s===value)",arg=f'{point[0]} {point[1]}',timeout=15000)

def go_to(page,point):
    panel(page,'Поиск')
    page.get_by_label('X / Z (м)',exact=True).fill(f'{point[0]} {point[1]}')
    page.get_by_role('button',name='Перейти',exact=True).click()
    coords(page,point)

def check_edit(page,name=RENAME,point=DRAFT):
    panel(page,'Метки')
    f=fields(page,name,point)
    expect(f.get_by_role('heading',name='Редактирование метки')).to_be_visible()
    return f

def guard_notice(page):
    expect(page.locator('.panel-notice')).to_contain_text('Сначала сохраните или отмените редактирование текущей метки.')

def candidate(page,w,h,worker=False):
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    open_map(page)
    if worker:
        page.wait_for_function("async()=>{const r=await navigator.serviceWorker.ready;return r.active?.state==='activated'}",timeout=60000)
        page.wait_for_timeout(1000)
        page.reload(wait_until='domcontentloaded')
        page.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
        expect(page.locator('.coordinate-value')).to_contain_text('13575',timeout=30000)
    before=storage(page);legacy=storage(page,LEGACY)
    # A renamed/moved-but-not-saved existing marker has its own draft position.
    edit(page)
    popup=select_anchor(page)
    coords(page,ANCHOR);copy_exact(page,ANCHOR)
    popup.get_by_role('button',name='Ближайшая колонка · 184 м',exact=True).click()
    expect(page.locator(POPUP)).to_have_count(1,timeout=30000)
    expect(page.locator(POPUP)).to_contain_text('X 13391.9 · Z 6276.5')
    coords(page,PUMP);copy_exact(page,PUMP)
    check_edit(page);assert storage(page)==before
    close_panel(page);close_popup(page);panel(page,'Метки')
    # Another personal marker from the list, then its actual marker on the map.
    page.locator('.marker-list .marker-focus').filter(has_text=OTHER['label']).click()
    coords(page,(OTHER['x'],OTHER['y']))
    close_panel(page);close_popup(page)
    # Navigate to the focus-marker view; select the visible yellow personal pin.
    page.wait_for_timeout(600)
    pin=page.locator('.native-map path[fill="#f5cb6b"][fill-opacity="1"]').last
    expect(pin).to_be_visible(timeout=30000)
    pin.click()
    coords(page,(OTHER['x'],OTHER['y']));copy_exact(page,(OTHER['x'],OTHER['y']))
    check_edit(page);assert storage(page)==before
    close_panel(page)
    bounds=page.locator('.native-map').bounding_box()
    page.locator('.native-map').click(position={'x':bounds['width']*.85,'y':bounds['height']*.78})
    expect(page.locator('.coordinate-value')).to_have_text(re.compile(r'Точка X \d+ · Z \d+ м'))
    check_edit(page);assert storage(page)==before
    # Deliberate direct coordinate navigation is also browsing, not relocation.
    go_to(page,(13400.4,6300.7));copy_exact(page,(13400.4,6300.7))
    check_edit(page);assert storage(page)==before
    # Direct singleton POI (rather than a selected-search pin) uses exact
    # source coords. Navigate nearby to avoid the selection-ring overlay.
    go_to(page,(13420,6300))
    poi=page.locator('.dayz-poi-icon[title="Водяная колонка"]').first
    expect(poi).to_be_visible(timeout=30000);poi.click()
    expect(page.locator(POPUP)).to_have_count(1,timeout=30000)
    expect(page.locator(POPUP)).to_contain_text('X 13391.9 · Z 6276.5')
    coords(page,PUMP);copy_exact(page,PUMP)
    check_edit(page);assert storage(page)==before
    # A full-index hit, which is not an alias-only quick index, retains decimals.
    go_to(page,(399,5169));panel(page,'Поиск')
    page.get_by_role('button',name='Все объекты',exact=True).click()
    page.locator('.search-panel input[type=search]').first.fill('VehicleMotorbike')
    full=page.locator('.search-panel > .object-results button').first
    expect(full).to_contain_text('X 398.7 · Z 5169.2 · 0 м',timeout=30000)
    full.click();expect(page.locator(POPUP)).to_have_count(1)
    expect(page.locator(POPUP)).to_contain_text('X 398.7 · Z 5169.2')
    coords(page,(398.7,5169.2));copy_exact(page,(398.7,5169.2))
    # Neither a different create action nor migration review can overwrite
    # the current edit. They are blocked pending explicit save/cancel.
    page.locator(POPUP).get_by_role('button',name='Создать метку здесь',exact=True).click()
    guard_notice(page);f=fields(page,RENAME,DRAFT)
    page.locator('.legacy-markers summary').click()
    page.locator('.legacy-markers .marker-focus').filter(has_text=OLD['label']).click()
    guard_notice(page);fields(page,RENAME,DRAFT)
    page.get_by_role('button',name='Изменить '+OTHER['label'],exact=True).click()
    guard_notice(page);fields(page,RENAME,DRAFT)
    page.get_by_role('button',name='Изменить '+ORIGINAL['label'],exact=True).click()
    fields(page,RENAME,DRAFT)
    assert storage(page)==before and storage(page,LEGACY)==legacy
    f.get_by_role('button',name='Сохранить метку',exact=True).click()
    expect(page.locator('.panel-notice')).to_contain_text('Метка обновлена.')
    assert marks(page)==[dict(id=ORIGINAL['id'],label=RENAME,x=DRAFT[0],y=DRAFT[1]),OTHER],marks(page)
    # No active edit: create-here prefills the exact selected source point.
    popup=select_anchor(page)
    popup.get_by_role('button',name='Создать метку здесь',exact=True).click()
    f=fields(page,'Солнечный',ANCHOR)
    f.get_by_role('button',name='Добавить метку',exact=True).click()
    expect(page.locator('.panel-notice')).to_contain_text('Метка добавлена.')
    stored=marks(page);assert len(stored)==3
    assert (stored[-1]['label'],stored[-1]['x'],stored[-1]['y'])==('Солнечный',*ANCHOR)
    fresh_id=stored[-1]['id'];assert fresh_id not in (ORIGINAL['id'],OTHER['id'])
    with page.expect_download(timeout=30000) as captured:
        page.get_by_role('button',name='Экспорт меток',exact=True).click()
    exported=json.loads(Path(captured.value.path()).read_bytes())
    assert exported['markers'][-1]==dict(label='Солнечный',x=ANCHOR[0],z=ANCHOR[1])
    # Explicitly relocating from the selected point remains possible; cancelling
    # afterwards changes neither the saved coordinates nor marker ID.
    page.get_by_role('button',name='Изменить Солнечный',exact=True).click()
    go_to(page,FUEL);f=check_edit(page,'Солнечный',ANCHOR)
    b=f.get_by_role('button',name=re.compile('Использовать выбранную точку'))
    expect(b).to_contain_text('X 13369.9 · Z 6611.6')
    b.click();fields(page,'Солнечный',FUEL)
    f.get_by_role('button',name='Отменить редактирование',exact=True).click()
    assert marks(page)==stored
    page.get_by_role('button',name='Изменить Солнечный',exact=True).click()
    f=check_edit(page,'Солнечный',ANCHOR)
    f.get_by_role('button',name=re.compile('Использовать выбранную точку')).click()
    fields(page,'Солнечный',FUEL)
    f.get_by_role('button',name='Сохранить метку',exact=True).click()
    expect(page.locator('.panel-notice')).to_contain_text('Метка обновлена.')
    assert marks(page)[-1]==dict(id=fresh_id,label='Солнечный',x=FUEL[0],y=FUEL[1])
    # A named new draft also retains coordinates during browsing and survives
    # create and legacy review attempts. Clear restores normal selected-point
    # prefill and lets another legacy/new draft start intentionally.
    panel(page,'Метки')
    form(page).get_by_label('Название').fill('QA unsaved new')
    popup=select_anchor(page)
    popup.get_by_role('button',name='Создать метку здесь',exact=True).click()
    expect(page.locator('.panel-notice')).to_contain_text('Сначала добавьте метку или сбросьте текущий черновик.')
    fields(page,'QA unsaved new',FUEL)
    page.locator('.legacy-markers .marker-focus').filter(has_text=OLD['label']).click()
    fields(page,'QA unsaved new',FUEL)
    form(page).get_by_role('button',name='Сбросить черновик',exact=True).click()
    fields(page,'',ANCHOR)
    page.locator('.legacy-markers .marker-focus').filter(has_text=OLD['label']).click()
    fields(page,OLD['label'],('',''))
    form(page).get_by_role('button',name='Сбросить черновик',exact=True).click()
    saved=storage(page);assert storage(page,LEGACY)==legacy
    # Stale regional popup cannot create or move a marker after region reset.
    page.get_by_role('button',name='Изменить Солнечный',exact=True).click()
    form(page).get_by_label('Название').fill('QA cancelled by region')
    popup=select_anchor(page)
    stale=popup.get_by_role('button',name='Создать метку здесь',exact=True).element_handle()
    close_panel(page)
    page.get_by_role('combobox',name='Регион',exact=True).select_option('livonia')
    expect(page.locator(POPUP)).to_have_count(0,timeout=30000)
    page.wait_for_timeout(500)
    before_coords=page.locator('.coordinate-value').inner_text()
    stale.evaluate('(button)=>button.click()')
    expect(page.locator('.coordinate-value')).to_have_text(before_coords)
    panel(page,'Метки')
    expect(form(page).get_by_role('heading',name='Новая метка')).to_be_visible()
    expect(form(page).get_by_label('Название')).to_have_value('')
    assert storage(page)==saved and storage(page,'dayz-native-map-v2:livonia') is None
    assert storage(page,LEGACY)==legacy and not errors,errors
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
    print(f'{w}x{h}'+(' active worker' if worker else '')+': exact quick/full/nearby/direct POI/personal pin + clipboard; protected active edits, explicit move/cancel, exact create/export, legacy and cross-region guard',flush=True)

if __name__=='__main__':
    baseline_mode=os.environ.get('DAYZ_EXPECT_BASELINE')=='1'
    worker_only=os.environ.get('DAYZ_MARKER_WORKER_ONLY')=='1'
    ordinary_only=os.environ.get('DAYZ_MARKER_ORDINARY_ONLY')=='1'
    with sync_playwright() as p:
        for w,h in [(320,700),(390,844)]:
            if not worker_only:
                browser=p.chromium.launch(executable_path=EXE,args=ARGS,proxy=PROXY)
                ctx=browser.new_context(viewport={'width':w,'height':h},service_workers='block',accept_downloads=True,ignore_https_errors=bool(PROXY))
                seed(ctx)
                try:
                    if baseline_mode:baseline(ctx.new_page(),w,h)
                    else:candidate(ctx.new_page(),w,h)
                finally:browser.close()
            if baseline_mode or ordinary_only:continue
            with tempfile.TemporaryDirectory(prefix='dayz-marker-edit-worker-') as profile:
                ctx=p.chromium.launch_persistent_context(profile,executable_path=EXE,args=ARGS,viewport={'width':w,'height':h},proxy=PROXY,ignore_https_errors=bool(PROXY),accept_downloads=True)
                seed(ctx)
                try:candidate(ctx.pages[0],w,h,True)
                finally:ctx.close()
