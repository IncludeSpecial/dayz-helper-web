"""Opt-in cold detailed viewport tests of the regional compact search. Requires running integration build."""
import os
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright,expect
BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
FIXTURES={
 'livonia':(2174,7461,[('Тополин','area','X 2173.9 · Z 7460.7'),('вода','water','X 1958.6 · Z 7020.8 · 490 м'),('вода','water-infra','X 1846.5 · Z 7174.2 · 435 м'),('заправка','fuel','X 2014.8 · Z 7364.9 · 186 м')],'StaticHeliCrash','Крушение вертолёта'),
 'sakhal':(13915,11778,[('вода','water-infra','X 13452.7 · Z 12275.2 · 679 м'),('заправка','fuel','X 13914.8 · Z 11778.2')],'StaticHeliCrash','Крушение вертолёта'),
 'nasdara':(13715,12758,[('вода','water-infra','X 13186.2 · Z 12094.4 · 849 м'),('заправка','fuel','X 13715.2 · Z 12757.9'),('Водовоз','event','X 13731.6 · Z 12853.2 · 97 м'),('вода','event','X 13731.6 · Z 12853.2 · 97 м')],'StaticWaterTruck','Водовоз'),
}

def check(p,r,w,h):
    browser=p.chromium.launch(executable_path=EXE,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'])
    c=browser.new_context(viewport={'width':w,'height':h},service_workers='block');page=c.new_page();req=[];errors=[]
    page.on('request',lambda q:req.append(urlparse(q.url).path));page.on('pageerror',lambda e:errors.append(str(e)))
    x,z,fixtures,raw,label=FIXTURES[r];full=f'/maps/data/{r}.json';quick=f'/maps/data/{r}-quick-search.json'
    try:
        page.goto(f'{BASE}/map?region={r}&mode=schematic&x={x}&z={z}&zoom=0',wait_until='domcontentloaded');expect(page.locator('.coordinate-value')).to_contain_text(str(x),timeout=30000);expect(page.locator('.coordinate-value')).to_contain_text(str(z))
        page.get_by_role('button',name='Поиск на карте',exact=True).click();expect(page.get_by_role('button',name='Быстрый поиск',exact=True)).to_have_attribute('aria-pressed','true');box=page.locator('.search-panel input[type=search]').first
        for q,kind,value in fixtures:
            box.fill(q);hit=page.locator(f'[data-search-group="{kind}"] .marker-focus').first;expect(hit).to_contain_text(value,timeout=30000)
        if r!='livonia':
            box.fill('вода');expect(page.locator('[data-search-group="water-infra"]')).to_be_visible();expect(page.locator('[data-search-group="water"]')).to_have_count(0);expect(page.locator('.search-panel')).to_contain_text('Это не означает отсутствия воды в игре.')
            if r=='nasdara':
                expect(page.locator('[data-search-group="event"]')).to_be_visible()
                expect(page.locator('[data-search-group="event"] .marker-focus').first).to_contain_text('Возможная позиция водовоза CE, наличие на сервере не гарантировано')
            else:
                expect(page.locator('[data-search-group="event"]')).to_have_count(0)
            box.fill('колонка');expect(page.get_by_text('Ничего не найдено в быстром индексе.',exact=False)).to_be_visible()
        assert req.count(quick)==1 and full not in req,req
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
        if w==390:
            page.get_by_role('button',name='Лут',exact=True).click();page.locator('.loot-panel input[type=search]').fill('BandageDressing');page.locator('.loot-panel .object-results button').filter(has_text='BandageDressing').first.click(timeout=30000);page.get_by_label('Уточнить по контейнерам и Tier').check(timeout=30000);expect(page.get_by_text('Совпали правила',exact=False)).to_be_visible(timeout=30000)
            assert req.count(full)==1 and f'/maps/data/{r}-compatibility.json' in req
            page.get_by_role('button',name='Поиск на карте',exact=True).click()
        page.get_by_role('button',name='Все объекты',exact=True).click();box.fill(raw);expect(page.locator('.search-panel .object-results button').first).to_contain_text(label,timeout=30000);assert req.count(full)==1,req
        assert not errors,errors
        print(f'{r} {w}×{h}: compact grouped search, no full in quick path, explicit raw lookup'+(', verified loot' if w==390 else ''))
    finally:browser.close()

if __name__=='__main__':
    with sync_playwright() as p:
        for r in FIXTURES:
            for w,h in [(320,700),(390,844)]:check(p,r,w,h)
