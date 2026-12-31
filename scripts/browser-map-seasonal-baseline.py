"""Opt-in Chromium QA on already built local DayZ Helper.
No external test state. Explicit seasonal asset stays separate.
"""
import os
import tempfile
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright, expect
BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
EXPLICIT='/maps/data/seasonal-christmas-2026.json'
EXAMPLES='/maps/data/seasonal-christmas-2026-baseline.json'
PREF='dayz-map-christmas-2026-baseline-v1'
OLD_PREF='dayz-map-christmas-2026-v1'
ARGS=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']
PANEL='[aria-label="Базовые рождественские примеры CE"]'
FLAG='seasonal%3Achristmas-2026-baseline'
CH=f'{BASE}/map?region=chernarus&mode=cartographic&x=6560.29&z=2462.12&zoom=0'
LI=f'{BASE}/map?region=livonia&mode=schematic&x=11517.86&z=6975.37&zoom=0'

def layers(page):
    button=page.get_by_role('button',name='Слои и метки',exact=True)
    if button.get_attribute('aria-expanded')!='true':button.click()
    expect(button).to_have_attribute('aria-expanded','true')

def close_panel(page):
    button=page.get_by_role('button',name='Закрыть панель карты')
    if button.is_visible():button.click()

def profile(page):
    return page.evaluate('(keys)=>Object.fromEntries(keys.map(k=>[k,localStorage.getItem(k)]))',[PREF,OLD_PREF])

def ordinary(p):
    for w,h in [(320,700),(390,844)]:
        browser=p.chromium.launch(executable_path=EXE,args=ARGS)
        ctx=browser.new_context(viewport={'width':w,'height':h},service_workers='block')
        page=ctx.new_page();req=[];errs=[]
        page.on('request',lambda r:req.append(urlparse(r.url).path));page.on('pageerror',lambda e:errs.append(str(e)))
        try:
            page.goto(CH,wait_until='domcontentloaded')
            expect(page.locator('.coordinate-value')).to_contain_text('6560',timeout=30000)
            layers(page);box=page.locator(PANEL);expect(box).to_be_visible(timeout=30000)
            expect(box.locator('input')).not_to_be_checked()
            assert EXAMPLES not in req and EXPLICIT not in req
            expect(page.locator('.seasonal-map-icon')).to_have_count(0)
            before=profile(page)
            # Direct fixture with opt-in public layer. Personal data is untouched.
            page.goto(CH+'&layers='+FLAG,wait_until='domcontentloaded')
            expect(page.locator('.seasonal-baseline-icon.seasonal-tree-icon')).to_be_visible(timeout=30000)
            page.locator('.seasonal-baseline-icon.seasonal-tree-icon').click()
            expect(page.locator('.leaflet-popup')).to_contain_text('Не сезонный файл координат.')
            expect(page.locator('.leaflet-popup')).to_contain_text('X 6560.29 · Z 2462.12')
            expect(page.locator('.leaflet-popup')).to_contain_text('не подтверждено')
            page.locator('.leaflet-popup-close-button').click()
            layers(page);expect(box).to_contain_text('13 примеров ёлок · 21 примеров саней')
            expect(box).to_contain_text('не из сезонного файла позиций')
            expect(box.locator('input')).to_be_checked()
            assert req.count(EXAMPLES)==1 and EXPLICIT not in req
            box.locator('input').uncheck();expect(page.locator('.seasonal-map-icon')).to_have_count(0)
            assert profile(page)==before
            close_panel(page);page.get_by_role('combobox',name='Регион',exact=True).select_option('sakhal');layers(page)
            expect(box).to_have_count(0)
            expect(page.locator('[aria-label="Рождественские события 2026"]')).to_be_visible()
            expect(page.locator('.seasonal-map-icon')).to_have_count(0)
            assert EXPLICIT not in req and not errs,errs
            print(f'{w}x{h}: standard examples default-off, exact tree and warning, uncached opt-in, shared preferences unchanged, no cross-region leakage')
        finally:browser.close()

def archive(p):
    browser=p.chromium.launch(executable_path=EXE,args=ARGS)
    ctx=browser.new_context(viewport={'width':390,'height':844},service_workers='block')
    ctx.add_init_script("{const D=Date; const t=Date.parse('2027-01-12T12:00:00Z'); class FixedDate extends D{constructor(...a){super(...(a.length?a:[t]));}static now(){return t}};window.Date=FixedDate;}")
    page=ctx.new_page();req=[];page.on('request',lambda r:req.append(urlparse(r.url).path))
    try:
        page.goto(LI+'&layers='+FLAG,wait_until='domcontentloaded')
        icon=page.locator('.seasonal-baseline-icon.seasonal-sleigh-icon')
        expect(icon).to_be_visible(timeout=30000);icon.click()
        expect(page.locator('.leaflet-popup')).to_contain_text('Архив · Пример саней')
        expect(page.locator('.leaflet-popup')).to_contain_text('X 11517.86 · Z 6975.37')
        page.locator('.leaflet-popup-close-button').click()
        layers(page);box=page.locator(PANEL)
        expect(box.locator('h3')).to_contain_text('Архив')
        expect(box).to_contain_text('17 примеров ёлок · 22 примеров саней')
        assert req.count(EXAMPLES)==1 and EXPLICIT not in req
        print('Livonia archive: exact sleigh and deduplicated counts, explicit asset not fetched')
    finally:browser.close()

def cancelled(p):
    browser=p.chromium.launch(executable_path=EXE,args=ARGS)
    ctx=browser.new_context(viewport={'width':390,'height':844},service_workers='block')
    page=ctx.new_page();held=[];errs=[]
    page.on('pageerror',lambda e:errs.append(str(e)))
    page.route('**'+EXAMPLES,lambda route:held.append(route))
    try:
        page.goto(CH+'&layers='+FLAG,wait_until='domcontentloaded')
        expect(page.locator('.coordinate-value')).to_contain_text('6560',timeout=30000)
        layers(page);expect(page.get_by_text('Загружаем базовые примеры CE…')).to_be_visible(timeout=30000)
        assert len(held)==1
        close_panel(page);page.get_by_role('combobox',name='Регион',exact=True).select_option('sakhal')
        try:held[0].fulfill(status=200,content_type='application/json',path='public'+EXAMPLES)
        except Exception:pass
        page.wait_for_timeout(500)
        expect(page.locator('.seasonal-map-icon')).to_have_count(0)
        assert not errs,errs
        print('Delayed baseline response cannot leak into explicit seasonal region')
    finally:browser.close()

def active(p):
    with tempfile.TemporaryDirectory(prefix='dayz-baseline-worker-') as folder:
        def start():return p.chromium.launch_persistent_context(folder,executable_path=EXE,args=ARGS,viewport={'width':390,'height':844})
        ctx=start();page=ctx.pages[0]
        keys={PREF:'{"livonia":true}',OLD_PREF:'{"nasdara":true}'}
        try:
            page.goto(CH+'&layers='+FLAG,wait_until='domcontentloaded')
            page.wait_for_function("async()=>{const r=await navigator.serviceWorker.ready;return r.active?.state==='activated'}",timeout=60000)
            page.wait_for_timeout(2000);page.reload(wait_until='domcontentloaded')
            page.wait_for_function('!!navigator.serviceWorker.controller',timeout=15000)
            page.evaluate('(keys)=>Object.entries(keys).forEach(([k,v])=>localStorage.setItem(k,v))',keys)
        finally:ctx.close()
        ctx=start();page=ctx.pages[0]
        try:
            for _ in range(2):
                page.goto(CH+'&layers='+FLAG,wait_until='domcontentloaded')
                page.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
                expect(page.locator('.seasonal-baseline-icon.seasonal-tree-icon')).to_be_visible(timeout=30000)
                assert profile(page)==keys
            print('Active worker: repeated direct standard-example link preserves both old/new preference bytes')
        finally:ctx.close()

if __name__=='__main__':
    with sync_playwright() as p:
        ordinary(p);archive(p);cancelled(p);active(p)
