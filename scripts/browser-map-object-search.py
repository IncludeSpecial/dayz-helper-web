"""Real browser regression for explicit ranked full index. Run against integrated build.
Fresh synthetic browser contexts only; no external service or real user data.
"""
import json
import os
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright,expect

BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
ARGS=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']
URL=BASE+'/map?region=chernarus&mode=cartographic&x=13575&z=6480&zoom=0&layers=poi%3Awater'
FULL='/maps/data/chernarus.json'
QUICK='/maps/data/chernarus-quick-search.json'
SEEDED={
 'dayz-map-layers:chernarus':'["water"]',
 'dayz-map-neutral-cartography-v1':'{"enabled":true,"layers":["poi:water"]}',
 'dayz-native-map-v2:chernarus':'{"extent":{"width":15360,"height":15360},"markers":[{"id":"local-marker","label":"Test marker","x":13400,"y":6500}]}',
 'dayz-map-routes-v1:chernarus':'{"draft":{"id":null,"name":"Test route","points":[{"x":13400,"z":6500}]},"routes":[]}'
}

def fresh(p,w=390,h=844,worker=False):
    browser=p.chromium.launch(executable_path=EXE,args=ARGS)
    context=browser.new_context(viewport={'width':w,'height':h},service_workers='allow' if worker else 'block')
    context.add_init_script('Object.entries('+json.dumps(SEEDED)+').forEach(([k,v])=>{if(localStorage.getItem(k)===null)localStorage.setItem(k,v)})')
    page=context.new_page();req=[];errors=[]
    page.on('request',lambda r:req.append(urlparse(r.url).path));page.on('pageerror',lambda e:errors.append(str(e)))
    return browser,page,req,errors

def start(page,worker=False):
    page.goto(URL,wait_until='domcontentloaded')
    if worker:
        page.wait_for_function("async()=>{const r=await navigator.serviceWorker.ready;return r.active?.state==='activated'}",timeout=60000)
        page.wait_for_timeout(1000);page.reload(wait_until='domcontentloaded')
        page.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
    expect(page.locator('.coordinate-value')).to_contain_text('13575',timeout=30000)
    expect(page.locator('.coordinate-value')).to_contain_text('6480')
    expect(page.locator('.map-scale')).to_contain_text('1 м/px')
    expect(page.locator('.workspace-banner')).to_contain_text('Временные слои из ссылки')
    return search(page)

def search(page):
    toggle=page.get_by_role('button',name='Поиск на карте',exact=True)
    if toggle.get_attribute('aria-expanded')!='true':toggle.click()
    return page.locator('.search-panel input[type=search]').first

def empty(page,box,query='мотоцикл'):
    box.fill(query)
    expect(page.get_by_text('Ничего не найдено в быстром индексе.',exact=True)).to_be_visible(timeout=30000)
    button=page.get_by_role('button',name='Искать по всем объектам',exact=True)
    expect(button).to_be_visible();expect(button).to_be_enabled()
    return button

def results(page):return page.locator('.search-panel > .object-results button')
def snapshot(page):return page.evaluate('(keys)=>Object.fromEntries(keys.map(k=>[k,localStorage.getItem(k)]))',list(SEEDED))
def first_result(page,expected='X 11250.6 · Z 5434.4 · 2549 м'):
    expect(results(page).first).to_contain_text(expected,timeout=30000)
    expect(results(page)).to_have_count(35)

def check(p,w,h,worker=False):
    browser,page,req,errors=fresh(p,w,h,worker)
    try:
        box=start(page,worker);button=empty(page,box)
        assert QUICK in req and FULL not in req,req
        if not worker:assert req.count(QUICK)==1,req
        before=snapshot(page);start_url=page.url
        # Native keyboard action is reachable; query is preserved.
        button.press('Enter')
        expect(box).to_have_value('мотоцикл');expect(page.get_by_role('button',name='Все объекты',exact=True)).to_have_attribute('aria-pressed','true')
        first_result(page);expect(page.get_by_text('Показано 35 из 97 совпадений.',exact=True)).to_be_visible()
        expect(page.locator('.search-panel')).to_contain_text('не положение игрока')
        expect(page.locator('.search-panel')).to_contain_text('не гарантия наличия ресурсов, транспорта или события')
        assert req.count(FULL)==1,req
        expect(page.locator('.coordinate-value')).to_contain_text('13575');expect(page.locator('.coordinate-value')).to_contain_text('6480')
        assert start_url==page.url and snapshot(page)==before
        expect(page.locator('.workspace-banner')).to_contain_text('Временные слои из ссылки')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
        box.fill('VehicleMotorbike');first_result(page)
        page.get_by_role('button',name='Быстрый поиск',exact=True).click();empty(page,box,'VehicleMotorbike').click();first_result(page)
        assert req.count(FULL)==1,req
        # Move the camera by the normal coordinate form, then retain/re-rank the query.
        page.get_by_label('X / Z (м)',exact=True).fill('399 5169')
        page.get_by_role('button',name='Перейти',exact=True).click()
        expect(page.locator('.coordinate-value')).to_contain_text('5169')
        box=search(page);expect(box).to_have_value('VehicleMotorbike');first_result(page,'X 398.7 · Z 5169.2 · 0 м')
        assert req.count(FULL)==1 and snapshot(page)==before and not errors,(req,errors)
        print(f'{w}x{h}'+(' active worker' if worker else '')+': explicit scope, exact nearest 35/97, raw lookup, camera re-rank, shared/local state intact')
    finally:browser.close()

def retry(p):
    browser,page,req,errors=fresh(p)
    held=[]
    page.route('**'+FULL,lambda route:held.append(route))
    try:
        box=start(page);empty(page,box).click()
        expect(page.get_by_text('Загружаем полный индекс для поиска…',exact=True)).to_be_visible(timeout=30000)
        assert len(held)==1 and req.count(FULL)==1,req
        held[0].fulfill(status=503,body='unavailable')
        retry_button=page.get_by_role('button',name='Повторить поиск',exact=True);expect(retry_button).to_be_visible(timeout=30000)
        expect(box).to_have_value('мотоцикл');page.unroute('**'+FULL);retry_button.click()
        first_result(page);assert req.count(FULL)==2 and not errors,(req,errors)
        print('Explicit full index delayed/failure retry retains query and ranks after success')
    finally:browser.close()

def stale(p):
    browser,page,req,errors=fresh(p)
    held=[];page.route('**'+FULL,lambda route:held.append(route))
    try:
        box=start(page);empty(page,box).click()
        expect(page.get_by_text('Загружаем полный индекс для поиска…',exact=True)).to_be_visible(timeout=30000)
        assert len(held)==1
        page.get_by_role('button',name='Закрыть панель карты',exact=True).click()
        page.get_by_role('combobox',name='Регион',exact=True).select_option('livonia')
        # Late reply may be refused by the cancelled request. Either way no old results.
        try:held[0].fulfill(status=200,content_type='application/json',path='public/maps/data/chernarus.json')
        except Exception:pass
        box=search(page);expect(box).to_have_value('')
        expect(page.get_by_role('button',name='Быстрый поиск',exact=True)).to_have_attribute('aria-pressed','true')
        box.fill('Тополин');expect(page.locator('[data-search-group="area"] .marker-focus').first).to_contain_text('Тополин',timeout=30000)
        expect(results(page)).to_have_count(0)
        before=snapshot(page);page.wait_for_timeout(300);assert snapshot(page)==before and not errors,(before,errors)
        print('Cancelled explicit full response cannot leak after region switch; current quick index remains available')
    finally:browser.close()

if __name__=='__main__':
    with sync_playwright() as p:
        for w,h in [(320,700),(390,844),(1440,900)]:check(p,w,h)
        retry(p);stale(p);check(p,390,844,True)
