"""Fresh-profile Chromium regression for nearby service links. Run against integrated build."""
import os
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright,expect
BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
ARGS=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']
FIXTURES={
 'chernarus':('cartographic',13575,6480,'Солнечный','Солнечный','X 13481.7 · Z 6116.1',('184','X 13391.9 · Z 6276.5','331'),('508','X 13369.9 · Z 6611.6','347')),
 'livonia':('schematic',2174,7461,'Тополин','Topolin · Тополин · запад','X 2173.9 · Z 7460.7',('490','X 1958.6 · Z 7020.8','206'),('186','X 2014.8 · Z 7364.9','239')),
}
POPUP='.leaflet-popup-content'

def state(page):
    return page.evaluate("""Object.fromEntries(Object.entries(localStorage).filter(([k])=>k.startsWith('dayz-map-layers:')||k.startsWith('dayz-map-neutral-cartography')||k.startsWith('dayz-native-map-v2:')||k.startsWith('dayz-map-routes-v1:')))""")

def run(p,region,w,h):
    browser=p.chromium.launch(executable_path=EXE,args=ARGS)
    context=browser.new_context(viewport={'width':w,'height':h},service_workers='block')
    context.add_init_script('try{localStorage.setItem("dayz-map-layers:'+region+'",JSON.stringify(["water"]));}catch{}')
    page=context.new_page();req=[];errors=[]
    page.on('request',lambda r:req.append(urlparse(r.url).path));page.on('pageerror',lambda e:errors.append(str(e)))
    mode,x,z,query,title,anchor,water,fuel=FIXTURES[region]
    full=f'/maps/data/{region}.json';quick=f'/maps/data/{region}-quick-search.json'
    popup=page.locator(POPUP)
    def search():
        # On desktop the search panel may remain open; only invoke the toolbar
        # when closed, because it is a toggle.
        field=page.locator('.search-panel input[type=search]').first
        if not field.is_visible():
            page.get_by_role('button',name='Поиск на карте',exact=True).click()
        return field
    def anchor_popup():
        box=search();box.fill(query)
        hit=page.locator('[data-search-group="area"] .marker-focus').first
        expect(hit).to_contain_text(anchor,timeout=30000)
        hit.click()
        expect(popup).to_have_count(1)
        expect(popup).to_contain_text('Ориентир группы спавна',timeout=30000)
        expect(popup).to_contain_text(anchor)
        expect(popup).to_contain_text('не от игрока')
        expect(popup).to_contain_text('Водная инфраструктура не считается колонкой')
        if w>=880 and box.is_visible():
            page.get_by_role('button',name='Закрыть панель карты').click()
        return popup.get_by_role('button',name='Ближайшая колонка · '+water[0]+' м',exact=True)

    try:
        page.goto(f'{BASE}/map?region={region}&mode={mode}&x={x}&z={z}&zoom=0',wait_until='domcontentloaded')
        expect(page.locator('.coordinate-value')).to_contain_text(str(x),timeout=30000)
        expect(page.locator('.coordinate-value')).to_contain_text(str(z))
        before=state(page)
        water_button=anchor_popup()
        expect(water_button).to_be_visible(timeout=30000)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
        water_button.click()
        expect(popup).to_have_count(1)
        expect(popup).to_contain_text(water[1])
        expect(popup).to_contain_text('наличие воды не гарантировано')
        expect(popup).to_contain_text('От ориентира «'+title+'» ('+anchor+'): '+water[0]+' м по прямой · '+water[2]+'° от севера карты. Не положение игрока.')
        expect(popup.locator('.popup-nearby-action')).to_have_count(1)
        assert popup.evaluate('e=>e.scrollWidth<=e.clientWidth+1')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
        popup.get_by_role('button',name='К району «'+title+'»',exact=True).click()
        expect(popup).to_have_count(1)
        expect(popup).to_contain_text(anchor)
        popup.get_by_role('button',name='Ближайшая заправка · '+fuel[0]+' м',exact=True).click()
        expect(popup).to_have_count(1)
        expect(popup).to_contain_text(fuel[1])
        expect(popup).to_contain_text('наличие топлива не гарантировано')
        expect(popup).to_contain_text('От ориентира «'+title+'» ('+anchor+'): '+fuel[0]+' м по прямой · '+fuel[2]+'° от севера карты. Не положение игрока.')
        assert popup.evaluate('e=>e.scrollWidth<=e.clientWidth+1')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
        popup.get_by_role('button',name='К району «'+title+'»',exact=True).click()
        expect(popup).to_have_count(1)
        expect(popup).to_contain_text(anchor)
        # Reopen the ordinary search, preserving scope and earlier query. No
        # extra compact/full asset request and no writes to personal features.
        expect(search()).to_have_value(query)
        expect(page.get_by_role('button',name='Быстрый поиск',exact=True)).to_have_attribute('aria-pressed','true')
        assert req.count(quick)==1 and full not in req,req
        assert state(page)==before,(before,state(page))
        # Capture a detached action then switch region; invoking it must not
        # bring the old region/selection back or move the new region camera.
        stale=page.locator(POPUP+' .popup-nearby-action').first.element_handle()
        page.get_by_role('button',name='Закрыть панель карты').click()
        page.get_by_role('combobox',name='Регион',exact=True).select_option('sakhal')
        expect(popup).to_have_count(0,timeout=30000)
        assert stale is not None
        page.wait_for_timeout(500)
        coords=page.locator('.coordinate-value').inner_text()
        stale.evaluate('(button)=>button.click()')
        expect(popup).to_have_count(0)
        expect(page.locator('.coordinate-value')).to_have_text(coords)
        expect(page.get_by_role('combobox',name='Регион',exact=True)).to_have_value('sakhal')
        assert not errors,errors
        print(f'{region} {w}×{h}: correct anchor/pump/fuel/back, no full index or personal changes; stale regional popup ignored')
    finally:browser.close()

if __name__=='__main__':
    with sync_playwright() as p:
        for w,h in [(320,700),(390,844),(1440,900)]:run(p,'chernarus',w,h)
        for w,h in [(320,700),(390,844)]:run(p,'livonia',w,h)
