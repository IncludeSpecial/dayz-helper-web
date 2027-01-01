"""Regression: existing Nasdara water-truck event is discoverable via water,
without changing possible-event classification or loading the full index."""
import os
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright,expect
BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
ARGS=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']
ROOT='/maps/data/'
DESC='Возможная позиция водовоза CE, наличие на сервере не гарантировано'

def state(page):
    return page.evaluate("""Object.fromEntries(Object.entries(localStorage).filter(([k])=>k.startsWith('dayz-map-')||k.startsWith('dayz-native-map-')))""")

def run(p,w,h):
    browser=p.chromium.launch(executable_path=EXE,args=ARGS)
    context=browser.new_context(viewport={'width':w,'height':h},service_workers='block')
    page=context.new_page();req=[];errors=[]
    page.on('request',lambda r:req.append(urlparse(r.url).path));page.on('pageerror',lambda e:errors.append(str(e)))
    try:
        # Exact publicly released #16 Nasdara overview link.
        page.goto(BASE+'/map?region=nasdara&mode=schematic&x=8192&z=8192&zoom=-6',wait_until='domcontentloaded')
        expect(page.locator('.coordinate-value')).to_contain_text('X 8192 · Z 8192',timeout=30000)
        # First-load defaults may hydrate after the camera on a cold network.
        # Compare user state only after the actual overview and defaults settle.
        page.wait_for_function("(path)=>performance.getEntriesByType('resource').some(r=>new URL(r.name).pathname===path)",arg=ROOT+'nasdara-overview-v1.json',timeout=30000)
        expect(page.get_by_test_id('point-overview-status')).to_have_count(1,timeout=30000)
        page.wait_for_function("()=>localStorage.getItem('dayz-map-layers:nasdara')!==null",timeout=30000)
        page.get_by_role('button',name='Поиск на карте',exact=True).click()
        expect(page.get_by_role('button',name='Быстрый поиск',exact=True)).to_have_attribute('aria-pressed','true')
        box=page.locator('.search-panel input[type=search]').first
        events=page.locator('[data-search-group="event"]')
        infra=page.locator('[data-search-group="water-infra"]')
        pump=page.locator('[data-search-group="water"]')
        before=state(page)
        for q in ['вода','Водовоз','StaticWaterTruck','вода']:
            box.fill(q)
            expect(events).to_be_visible(timeout=30000)
            expect(events).to_contain_text('Возможные события CE')
            first=events.locator('.marker-focus').first
            expect(first).to_contain_text('Водовоз')
            expect(first).to_contain_text(DESC)
            expect(first).to_contain_text('X 7889.3 · Z 8073.4 · 325 м')
            expect(events.locator('.marker-focus')).to_have_count(5)
            expect(pump).to_have_count(0)
            if q=='вода':
                expect(infra).to_be_visible()
                expect(infra).to_contain_text('не питьевые источники')
                expect(infra.locator('.marker-focus')).to_have_count(5)
                expect(infra.locator('.marker-focus').first).to_contain_text('не питьевой источник')
            else:
                expect(infra).to_have_count(0)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
            assert req.count(ROOT+'nasdara-quick-search.json')==1 and ROOT+'nasdara.json' not in req,req
        first.click()
        popup=page.locator('.leaflet-popup-content')
        expect(popup).to_contain_text(DESC)
        expect(popup).to_contain_text('Класс: StaticWaterTruck')
        expect(popup.locator('.popup-nearby-action')).to_have_count(0)
        # Exact coordinate readout is supplied independently by marker fix.
        assert popup.evaluate('e=>e.scrollWidth<=e.clientWidth+1')
        page.get_by_role('button',name='Поиск на карте',exact=True).click()
        expect(box).to_have_value('вода')
        expect(page.get_by_role('button',name='Быстрый поиск',exact=True)).to_have_attribute('aria-pressed','true')
        expect(events).to_be_visible()
        assert req.count(ROOT+'nasdara-quick-search.json')==1 and ROOT+'nasdara.json' not in req,req
        assert state(page)==before,(before,state(page))
        assert not errors,errors
        print(f'nasdara {w}×{h}: all three queries at released overview, nearest event 325 m, separate infrastructure, popup/back, no full index or preference change')
    finally:
        browser.close()

if __name__=='__main__':
    with sync_playwright() as p:
        for w,h in [(320,700),(390,844)]:run(p,w,h)
