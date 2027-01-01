"""Coordinate jumps preserve deliberate vector zoom while bringing overview into detail.

Synthetic fresh browser profiles only. Run against an already-running integrated build.
DAYZ_BASE_URL=http://127.0.0.1:3100 DAYZ_CHROMIUM=/tmp/chromium python -u scripts/browser-map-coordinate-zoom.py
Set DAYZ_EXPECT_BASELINE=1 to reproduce #18 on production instead.
"""
import json
import os
import tempfile
from urllib.parse import parse_qs,urlencode,urlparse
from playwright.sync_api import sync_playwright,expect

BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
ARGS=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']
PROXY={'server':os.environ['HTTPS_PROXY']} if BASE.startswith('https') and 'HTTPS_PROXY' in os.environ else None
MARKS='dayz-native-map-v2:chernarus'
ROUTES='dayz-map-routes-v1:chernarus'
MARK={'id':'qa-existing','label':'QA existing','x':13418.25,'y':6357.75}
LAYER_VALUES='poi:water,natural:sea'
SEED={
    MARKS:json.dumps({'extent':{'width':15360,'height':15360},'markers':[MARK]}),
    ROUTES:json.dumps({'routes':[{'id':'qa-route','name':'QA route','points':[{'x':13418.25,'z':6357.75},{'x':13420,'z':6358}]}],'draft':{'id':None,'name':'QA unsaved route','points':[{'x':13418.25,'z':6357.75}]}}),
    'dayz-map-layers:chernarus':'["water"]',
}
START=(13418,6357)
TARGET=(13575,6480)
DECIMAL=(13418.25,6357.75)
DRAFT=(13391.9,6276.5)

def link(mode,zoom):
    return BASE+'/map?'+urlencode(dict(region='chernarus',mode=mode,x=START[0],z=START[1],zoom=zoom,layers=LAYER_VALUES))

def seed(ctx):
    ctx.add_init_script('Object.entries('+json.dumps(SEED)+').forEach(([k,v])=>{if(localStorage.getItem(k)===null)localStorage.setItem(k,v)})')
    ctx.grant_permissions(['clipboard-read','clipboard-write'],origin=BASE)

def saved(page):
    return page.evaluate("()=>Object.fromEntries(Object.keys(localStorage).filter(k=>k.startsWith('dayz-map-')||k.startsWith('dayz-native-map-')).sort().map(k=>[k,localStorage.getItem(k)]))")

def panel(page,name):
    tab=page.locator('#map-panel .panel-tabs').get_by_role('button',name=name,exact=True)
    if not tab.is_visible():
        page.get_by_role('button',name='Поиск на карте',exact=True).click()
    tab.click()
    expect(tab).to_have_attribute('aria-pressed','true')

def coords(page,point):
    expect(page.locator('.coordinate-value')).to_contain_text(f'X {point[0]} · Z {point[1]}',timeout=30000)

def camera(page,layers=False):
    page.get_by_role('button',name='Ссылка на карту',exact=True).click()
    field=page.locator('.share-box input')
    expect(field).to_be_visible(timeout=15000)
    if layers:page.get_by_role('button',name='Ссылка со слоями',exact=True).click()
    params=parse_qs(urlparse(field.input_value()).query)
    page.locator('.share-box').get_by_role('button',name='Закрыть',exact=True).click()
    return {k:v[0] for k,v in params.items()}

def go(page,point):
    panel(page,'Поиск')
    page.get_by_label('X / Z (м)',exact=True).fill(f'{point[0]} {point[1]}')
    page.get_by_role('button',name='Перейти',exact=True).click()
    creds=page.locator('.coordinate-value')
    coords(page,point)
    expect(page.get_by_role('button',name='Закрыть панель карты',exact=True)).not_to_be_visible()
    assert creds.is_visible()

def edit_marker(page):
    panel(page,'Метки')
    page.get_by_role('button',name='Изменить QA existing',exact=True).click()
    f=page.locator('.personal-panel .marker-form:visible')
    f.get_by_label('Название').fill('QA unsaved marker')
    f.get_by_label('X',exact=True).fill(str(DRAFT[0]))
    f.get_by_label('Z',exact=True).fill(str(DRAFT[1]))

def marker_kept(page):
    panel(page,'Метки')
    f=page.locator('.personal-panel .marker-form:visible')
    expect(f.get_by_role('heading',name='Редактирование метки')).to_be_visible()
    expect(f.get_by_label('Название')).to_have_value('QA unsaved marker')
    expect(f.get_by_label('X',exact=True)).to_have_value(str(DRAFT[0]))
    expect(f.get_by_label('Z',exact=True)).to_have_value(str(DRAFT[1]))

def ready(page,mode,zoom):
    page.goto(link(mode,zoom),wait_until='domcontentloaded',timeout=90000)
    coords(page,START)
    if zoom==1:expect(page.locator('.map-scale')).to_have_text('0,5 м/px',timeout=30000)
    # A shared temporary layer setting keeps this ordinary browsing test
    # independent of default layer preference writes during initial hydration.
    expect(page.locator('.workspace-banner')).to_be_visible(timeout=30000)
    page.wait_for_timeout(800)

def run(page,mode,zoom,baseline=False,worker=False):
    errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
    ready(page,mode,zoom)
    if worker:
        page.wait_for_function("async()=>{const r=await navigator.serviceWorker.ready;return r.active?.state==='activated'}",timeout=60000)
        page.wait_for_timeout(1000)
        page.reload(wait_until='domcontentloaded',timeout=90000)
        page.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
        coords(page,START)
    initial=camera(page,layers=True)
    assert float(initial['zoom'])==zoom,initial
    assert set(initial['layers'].split(','))==set(LAYER_VALUES.split(',')),initial
    if not baseline:edit_marker(page)
    before=saved(page)
    go(page,TARGET)
    expected=0 if baseline or zoom<0 else zoom
    scale='1 м/px' if expected==0 else '0,5 м/px'
    expect(page.locator('.map-scale')).to_have_text(scale)
    actual=camera(page,layers=True)
    assert float(actual['zoom'])==expected,actual
    assert actual['mode']==mode and abs(float(actual['x'])-TARGET[0])<=0.5 and abs(float(actual['z'])-TARGET[1])<=0.5,actual
    assert actual['layers']==initial['layers'],actual
    if not baseline:
        marker_kept(page)
        go(page,DECIMAL)
        expect(page.locator('.map-scale')).to_have_text(scale)
        page.get_by_role('button',name='Копировать X/Z',exact=True).click()
        page.wait_for_function("(value)=>navigator.clipboard.readText().then(s=>s===value)",arg=f'{DECIMAL[0]} {DECIMAL[1]}',timeout=15000)
        marker_kept(page)
        panel(page,'Поиск')
        page.get_by_role('button',name='Быстрый поиск',exact=True).click()
        page.locator('.search-panel input[type=search]').first.fill('Солнечный')
        anchor=page.locator('[data-search-group="area"] .marker-focus').first
        expect(anchor).to_contain_text('X 13481.7 · Z 6116.1',timeout=30000)
        anchor.click()
        coords(page,(13481.7,6116.1))
        expect(page.locator('.map-scale')).to_have_text(scale)
        search_camera=camera(page,layers=True)
        assert float(search_camera['zoom'])==expected,search_camera
        assert search_camera['layers']==initial['layers'],search_camera
        marker_kept(page)
        assert saved(page)==before,(saved(page),before)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
    assert not errs,errs
    print(f'{mode} zoom {zoom} → {expected}; worker={worker}; exact coordinates/layers'+(' BASELINE reset' if baseline else ', and synthetic draft/prefs unchanged'),flush=True)

if __name__=='__main__':
    baseline=os.environ.get('DAYZ_EXPECT_BASELINE')=='1'
    worker_only=os.environ.get('DAYZ_COORD_WORKER_ONLY')=='1'
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=EXE,args=ARGS,proxy=PROXY)
        try:
            if not worker_only:
                for w,h in [(320,700),(390,844)]:
                    cases=[('cartographic',1)] if baseline else [(mode,zoom) for mode in ('cartographic','schematic') for zoom in (1,-2.5)]
                    for mode,zoom in cases:
                        ctx=browser.new_context(viewport={'width':w,'height':h},service_workers='block',ignore_https_errors=bool(PROXY))
                        seed(ctx)
                        try:run(ctx.new_page(),mode,zoom,baseline)
                        finally:ctx.close()
        finally:browser.close()
        if not baseline and os.environ.get('DAYZ_SKIP_ACTIVE_WORKER')!='1':
            for w,h in [(320,700),(390,844)]:
                with tempfile.TemporaryDirectory(prefix='dayz-coordinate-zoom-') as profile:
                    ctx=pw.chromium.launch_persistent_context(profile,executable_path=EXE,args=ARGS,viewport={'width':w,'height':h})
                    seed(ctx)
                    try:run(ctx.pages[0],'cartographic',1,False,True)
                    finally:ctx.close()
