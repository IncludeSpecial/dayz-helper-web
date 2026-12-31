"""Opt-in regression of active-worker shared links and delayed season requests.
Only synthetic, fresh browser profiles. Run against already-running local build.
"""
import os
import tempfile
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright,expect
BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
ARGS=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']
CH=BASE+'/map?region=chernarus&mode=cartographic&x=13496&z=4819&zoom=0&layers=roads%3Araster-pilot%2Cnatural%3Asea'

def active(p):
    with tempfile.TemporaryDirectory(prefix='dayz-worker-profile-') as profile:
        def start():return p.chromium.launch_persistent_context(profile,executable_path=EXE,args=ARGS,viewport={'width':390,'height':844})
        ctx=start();page=ctx.pages[0]
        keys={'dayz-map-layers:chernarus':'["water"]','dayz-map-road-pilot-v1':'false','dayz-map-christmas-2026-v1':'{"nasdara":true}','dayz-map-neutral-cartography-v1':'{"enabled":true,"layers":["poi:water","natural:sea"]}'}
        try:
            page.goto(CH,wait_until='domcontentloaded')
            page.wait_for_function("async()=>{const r=await navigator.serviceWorker.ready;return r.active?.state==='activated'}",timeout=60000)
            page.wait_for_timeout(2000); page.reload(wait_until='domcontentloaded')
            page.wait_for_function('!!navigator.serviceWorker.controller',timeout=15000)
            page.evaluate('(keys)=>Object.entries(keys).forEach(([k,v])=>localStorage.setItem(k,v))',keys)
        finally:ctx.close()
        # Installed app starts again with its previously activated worker and state.
        ctx=start();page=ctx.pages[0];errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        try:
            for _ in range(2):
                page.goto(CH,wait_until='domcontentloaded');page.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
                expect(page.locator('.coordinate-value')).to_contain_text('13496',timeout=30000)
                expect(page.locator('.coordinate-value')).to_contain_text('4819')
                expect(page.locator('.leaflet-roadPilot-pane canvas')).to_be_visible(timeout=30000)
                page.get_by_role('button',name='Поиск на карте',exact=True).click()
                page.locator('.search-panel input[type=search]').first.fill('вода')
                expect(page.locator('[data-search-group="water"] .marker-focus').first).to_be_visible(timeout=30000)
                assert page.evaluate('(keys)=>Object.fromEntries(Object.keys(keys).map(k=>[k,localStorage.getItem(k)]))',keys)==keys
            page.locator('.workspace-banner').get_by_role('button',name='Мои слои').click()
            page.get_by_role('button',name='Слои и метки',exact=True).click()
            expect(page.locator('input[value="water"]')).to_be_checked(timeout=30000)
            expect(page.get_by_role('checkbox',name='Ориентировочные дороги со снимка (пилот)')).not_to_be_checked()
            assert page.evaluate('(keys)=>Object.fromEntries(Object.keys(keys).map(k=>[k,localStorage.getItem(k)]))',keys)==keys
            assert not errors,errors
            print('Active service worker: repeated direct share, road canvas/quick search, personal layer restoration and exact old local preferences intact')
        finally:ctx.close()

def cancelled(p):
    browser=p.chromium.launch(executable_path=EXE,args=ARGS)
    ctx=browser.new_context(viewport={'width':390,'height':844},service_workers='block');page=ctx.new_page();held=[];errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.route('**/maps/data/seasonal-christmas-2026.json',lambda route:held.append(route))
    try:
        page.goto(BASE+'/map?region=sakhal&mode=schematic&x=2641&z=6008&zoom=0&layers=seasonal%3Achristmas-2026',wait_until='domcontentloaded')
        expect(page.locator('.coordinate-value')).to_contain_text('2641',timeout=30000)
        page.get_by_role('button',name='Слои и метки',exact=True).click()
        expect(page.get_by_text('Загружаем сезонные точки…')).to_be_visible(timeout=30000)
        assert len(held)==1
        page.get_by_role('button',name='Закрыть панель карты').click();page.get_by_role('combobox',name='Регион',exact=True).select_option('chernarus')
        # Fetch was cancelled; if intercept can still fulfill, late bytes must not leak markers.
        try:held[0].fulfill(status=200,content_type='application/json',path='public/maps/data/seasonal-christmas-2026.json')
        except Exception:pass
        page.wait_for_timeout(500)
        expect(page.locator('.seasonal-map-icon')).to_have_count(0)
        assert not errors,errors
        print('Delayed seasonal request cannot leak into Chernarus after switching region')
    finally:browser.close()

if __name__=='__main__':
    with sync_playwright() as p:active(p);cancelled(p)
