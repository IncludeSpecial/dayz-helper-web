"""Opt-in cold overview browser regression. Use an integrated build + Chromium.
DAYZ_BASE_URL=http://127.0.0.1:3100 DAYZ_CHROMIUM=/tmp/chromium python scripts/browser-map-overview.py
All preferences are synthetic, local to fresh contexts.
"""
import os,tempfile
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright,expect
BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
ARGS=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']
FULL='/maps/data/chernarus.json';OVERVIEW='/maps/data/chernarus-overview-v1.json';MANIFEST='/maps/vector/manifest.json'
PREF='dayz-map-neutral-cartography-v1'

def fresh(p,w=390,h=844,seed=None):
    browser=p.chromium.launch(executable_path=EXE,args=ARGS)
    ctx=browser.new_context(viewport={'width':w,'height':h},service_workers='block')
    if seed:ctx.add_init_script(seed)
    page=ctx.new_page();req=[];err=[]
    page.on('request',lambda r:req.append(urlparse(r.url).path));page.on('pageerror',lambda e:err.append(str(e)))
    return browser,page,req,err

def cold(page,width,req):
    page.goto(BASE+'/map',wait_until='domcontentloaded')
    expect(page.locator('.dayz-poi-icon').first).to_be_visible(timeout=30000)
    expect(page.locator('.dayz-poi-icon')).to_have_count(33 if width==320 else 51,timeout=30000)
    assert req.count(OVERVIEW)==1 and FULL not in req and MANIFEST not in req,req

def layers(page):
    page.get_by_role('button',name='Слои и метки',exact=True).click()
    return page.get_by_test_id('point-overview-status')

def search(page):
    page.get_by_role('button',name='Поиск на карте',exact=True).click()
    return page.locator('.search-panel input[type=search]').first

def restore_check(p,w,h):
    browser,page,req,err=fresh(p,w,h)
    try:
        cold(page,w,req);expect(layers(page)).to_be_visible()
        # Enabling a category outside the fast subset loads the exact full file once.
        page.locator('input[value="industrial"]').check()
        expect(page.get_by_test_id('point-overview-status')).to_have_count(0,timeout=30000)
        expect(page.locator('input[value="industrial"]')).to_be_checked()
        assert req.count(FULL)==1,req
        page.get_by_role('button',name='Закрыть панель карты').click()
        box=search(page);page.get_by_role('button',name='Все объекты',exact=True).click();box.fill('Train_Accident_Solnichniy')
        expect(page.locator('.search-panel .object-results button').first).to_contain_text('Поезд · Солнечный',timeout=30000)
        assert req.count(FULL)==1,req
        assert not err,err
        print(f'{w}x{h}: cold ordinary overview exact marker baseline, additional category, full raw lookup')
    finally:browser.close()

def detail_and_compatibility(p):
    browser,page,req,err=fresh(p)
    try:
        cold(page,390,req);box=search(page);box.fill('Солнечный')
        choice=page.locator('[data-search-group="area"] .marker-focus').first
        expect(choice).to_contain_text('X 13481.7 · Z 6116.1',timeout=30000)
        before=page.evaluate(f'localStorage.getItem({PREF!r})');choice.click()
        expect(page.locator('.leaflet-popup-content')).to_contain_text('Ориентир группы спавна')
        expect(page.get_by_test_id('point-overview-status')).to_have_count(0,timeout=30000)
        page.wait_for_function("performance.getEntriesByType('resource').some(r=>r.name.includes('/maps/vector/chernarus/'))",timeout=30000)
        assert req.count(MANIFEST)==1 and FULL not in req,req
        assert page.evaluate(f'localStorage.getItem({PREF!r})')==before
        page.get_by_role('button',name='Поиск на карте',exact=True).click();page.get_by_role('button',name='Лут',exact=True).click()
        page.locator('.loot-panel input[type=search]').fill('BandageDressing')
        page.locator('.loot-panel .object-results button').filter(has_text='BandageDressing').first.click(timeout=30000)
        page.get_by_label('Уточнить по контейнерам и Tier').check(timeout=30000)
        expect(page.get_by_text('Совпали правила',exact=False)).to_be_visible(timeout=30000)
        assert req.count(FULL)==1 and not err,(req,err)
        print('Overview quick focus promotes to viewport shards; advanced compatibility loads and verifies full exact file')
    finally:browser.close()

def saved_and_failed(p):
    # Explicit non-basic saved preset bypasses the overview.
    browser,page,req,err=fresh(p,seed='localStorage.setItem("'+PREF+'",JSON.stringify({enabled:true,layers:["poi:industrial"]}))')
    try:
        page.goto(BASE+'/map',wait_until='domcontentloaded');expect(page.locator('.dayz-poi-icon').first).to_be_visible(timeout=30000)
        assert FULL in req and OVERVIEW not in req,req
        expect(page.locator('.dayz-poi-icon').first).to_be_visible()
        print('Non-basic saved preset bypasses overview')
        assert not err,err
    finally:browser.close()
    browser,page,req,err=fresh(p)
    try:
        page.route('**'+OVERVIEW,lambda r:r.fulfill(status=200,content_type='application/json',body='{}'))
        page.goto(BASE+'/map',wait_until='domcontentloaded');expect(page.locator('.dayz-poi-icon').first).to_be_visible(timeout=30000)
        assert req.count(OVERVIEW)==1 and req.count(FULL)==1 and not err,(req,err)
        print('Malformed overview falls back to original full file')
    finally:browser.close()
    browser,page,req,err=fresh(p)
    try:
        cold(page,390,req);expect(layers(page)).to_be_visible()
        page.route('**'+FULL,lambda r:r.abort());page.locator('input[value="industrial"]').check()
        expect(page.get_by_test_id('point-overview-loading')).to_contain_text('Дополнительные объекты недоступны',timeout=30000)
        expect(page.get_by_test_id('point-overview-status')).to_have_count(1)
        page.unroute('**'+FULL);page.get_by_role('button',name='Повторить объекты').click()
        expect(page.get_by_test_id('point-overview-status')).to_have_count(0,timeout=30000)
        assert req.count(FULL)==2 and not err,(req,err)
        print('Additional-category failure keeps valid subset and shows explicit retry')
    finally:browser.close()

def changed_while_pending(p):
    # The shared basic view starts the overview, but before its response the
    # reader returns to a saved non-basic personal preset. Never treat its
    # unsupported category as complete; upgrade with the original full bytes.
    browser,page,req,err=fresh(p,seed='localStorage.setItem("'+PREF+'",JSON.stringify({enabled:true,layers:["poi:industrial"]}))');held=[]
    try:
        page.route('**'+OVERVIEW,lambda route:held.append(route))
        page.goto(BASE+'/map?region=chernarus&mode=cartographic&x=7680&z=7680&zoom=-6&layers=poi%3Awater',wait_until='domcontentloaded')
        expect(page.locator('.workspace-banner')).to_be_visible(timeout=30000)

        for _ in range(50):
            if held:break
            page.wait_for_timeout(100)
        assert len(held)==1,req
        before=page.evaluate(f'localStorage.getItem({PREF!r})')
        page.locator('.workspace-banner').get_by_role('button',name='Мои слои').click()
        held[0].fulfill(status=200,content_type='application/json',path='public/maps/data/chernarus-overview-v1.json')
        expect(page.locator('.dayz-poi-icon').first).to_be_visible(timeout=30000)
        page.get_by_role('button',name='Слои и метки',exact=True).click()
        expect(page.locator('input[value="industrial"]')).to_be_checked(timeout=30000)
        expect(page.get_by_test_id('point-overview-status')).to_have_count(0,timeout=30000)
        assert req.count(FULL)==1 and page.evaluate(f'localStorage.getItem({PREF!r})')==before and not err,(req,err)
        print('Saved non-basic choice restored while overview was pending: exact full data, unchanged preferences')
    finally:browser.close()

def cancelled(p):
    browser,page,req,err=fresh(p);held=[]
    try:
        page.route('**'+OVERVIEW,lambda route:held.append(route));page.goto(BASE+'/map',wait_until='domcontentloaded')
        page.wait_for_function("document.querySelector('.native-map.leaflet-container')!==null",timeout=30000)
        expect(page.get_by_role('combobox',name='Регион',exact=True)).to_have_value('chernarus',timeout=30000)

        for _ in range(50):
            if held:break
            page.wait_for_timeout(100)
        assert len(held)==1,req
        page.get_by_role('combobox',name='Регион',exact=True).select_option('livonia')
        try:held[0].fulfill(status=200,content_type='application/json',path='public/maps/data/chernarus-overview-v1.json')
        except Exception:pass
        expect(page.locator('.dayz-poi-icon').first).to_be_visible(timeout=30000)
        assert '/maps/data/livonia-overview-v1.json' in req and '/maps/data/livonia.json' not in req
        expect(page.get_by_test_id('point-overview-status')).to_have_count(1)
        assert not err,err
        print('Delayed overview cancelled on region switch; no stale Chernarus overview')
    finally:browser.close()

def active(p):
    with tempfile.TemporaryDirectory(prefix='dayz-overview-worker-') as profile:
        def start():return p.chromium.launch_persistent_context(profile,executable_path=EXE,args=ARGS,viewport={'width':390,'height':844})
        ctx=start();page=ctx.pages[0]
        try:
            page.goto(BASE+'/map',wait_until='domcontentloaded')
            page.wait_for_function("async()=>{const r=await navigator.serviceWorker.ready;return r.active?.state==='activated'}",timeout=60000)
            page.wait_for_timeout(2000);page.reload(wait_until='domcontentloaded');page.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
            page.evaluate(f'localStorage.setItem({PREF!r},JSON.stringify({{enabled:true,layers:["poi:water","natural:sea"]}}))')
        finally:ctx.close()
        ctx=start();page=ctx.pages[0];req=[];page.on('request',lambda r:req.append(urlparse(r.url).path))
        try:
            page.goto(BASE+'/map',wait_until='domcontentloaded');page.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
            expect(page.locator('.dayz-poi-icon').first).to_be_visible(timeout=30000)
            expect(layers(page)).to_be_visible();expect(page.locator('input[value="water"]')).to_be_checked();expect(page.locator('input[value="fuel"]')).not_to_be_checked()
            assert FULL not in req and OVERVIEW in req,req
            print('Active worker persistent profile loads saved basic subset without full data')
        finally:ctx.close()

if __name__=='__main__':
    with sync_playwright() as p:
        restore_check(p,320,700);restore_check(p,390,844);detail_and_compatibility(p);saved_and_failed(p);changed_while_pending(p);cancelled(p);active(p)
