"""Opt-in Chromium QA of the expanded Chernarus and Christmas layers.
Requires an already running build and Playwright; fresh synthetic local profiles only.
DAYZ_BASE_URL=http://127.0.0.1:3100 DAYZ_CHROMIUM=/tmp/chromium python scripts/browser-map-layer-cycle.py
"""
import os
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright, expect
BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
ROAD='/maps/data/natural/chernarus-raster-road-pilot-v3.geojson'
OLD_ROAD='/maps/data/natural/chernarus-raster-road-pilot.geojson'
SEASON='/maps/data/seasonal-christmas-2026.json'
PREF='dayz-map-christmas-2026-v1'
ARGS=['--no-sandbox','--disable-dev-shm-usage','--single-process','--no-zygote','--disable-gpu']
def launch(p,w=390,h=844,workers='block',archive=False):
    browser=p.chromium.launch(executable_path=EXE,args=ARGS)
    context=browser.new_context(viewport={'width':w,'height':h},service_workers=workers)
    if archive:
        context.add_init_script("""{const D=Date; const t=Date.parse('2027-01-12T12:00:00Z'); class FixedDate extends D{constructor(...a){super(...(a.length?a:[t]));}static now(){return t}};window.Date=FixedDate;}""")
    page=context.new_page(); requests=[];errors=[]
    page.on('request',lambda r:requests.append(urlparse(r.url).path));page.on('pageerror',lambda e:errors.append(str(e)))
    return browser,context,page,requests,errors

def layers(page):
    button=page.get_by_role('button',name='Слои и метки',exact=True)
    if button.get_attribute('aria-expanded')!='true':button.click()
    expect(button).to_have_attribute('aria-expanded','true')

def close_panel(page):
    button=page.get_by_role('button',name='Закрыть панель карты')
    if button.is_visible():button.click()

def assert_canvas(page):
    canvas=page.locator('.leaflet-roadPilot-pane canvas')
    expect(canvas).to_be_visible(timeout=30000)
    page.wait_for_function("""()=>{const c=document.querySelector('.leaflet-roadPilot-pane canvas');if(!c)return false;const a=c.getContext('2d').getImageData(0,0,c.width,c.height).data;for(let i=3;i<a.length;i+=4)if(a[i])return true;return false;}""",timeout=30000)

def roads(p,w,h):
    browser,context,page,requests,errors=launch(p,w,h)
    try:
        # Old published link remains usable and loads new versioned asset.
        page.goto(BASE+'/map?region=chernarus&mode=cartographic&x=13418&z=6480&zoom=0&layers=roads%3Araster-pilot%2Cnatural%3Asea%2Cce%3Arail',wait_until='domcontentloaded')
        expect(page.locator('.coordinate-value')).to_contain_text('13418',timeout=30000);assert_canvas(page)
        layers(page);expect(page.get_by_text('Пилот загружен · всего участков: 77.')).to_be_visible(timeout=30000)
        assert ROAD in requests and OLD_ROAD not in requests
        before=page.evaluate("localStorage.getItem('dayz-map-road-pilot-v1')")
        # Visit 3 new source-confirmed bands via the map's own controls.
        for area,x in [('east-south','13496'),('southwest','2809'),('north','6364'),('central-west','7511'),('south-bypass','7549'),('west-inland','2479')]:
            layers(page);page.get_by_role('combobox',name='Район трассировки').select_option(area);page.get_by_role('button',name='К району пилота').click();expect(page.locator('.coordinate-value')).to_contain_text(x);assert_canvas(page)
        assert page.evaluate("localStorage.getItem('dayz-map-road-pilot-v1')")==before
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
        assert not errors,errors
        print(f'{w}x{h}: v3 roads rendered, 6 sample areas, old link and saved preferences intact')
    finally:browser.close()

def season(p,region,x,z,tree,sleigh,archive=False):
    browser,context,page,requests,errors=launch(p,390,844,archive=archive)
    try:
        # Shared override must not persist to a fresh recipient's storage.
        page.goto(BASE+f'/map?region={region}&mode=schematic&x={x}&z={z}&zoom=0&layers=seasonal%3Achristmas-2026',wait_until='domcontentloaded')
        expect(page.locator('.map-scale')).to_contain_text('1',timeout=30000)
        expect(page.locator('.seasonal-tree-icon').first).to_be_visible(timeout=30000)
        layers(page);box=page.locator('[aria-label="Рождественские события 2026"]');expect(box).to_be_visible(timeout=30000)
        expect(box).to_contain_text(f'{tree} возможных позиций ёлок · {sleigh} позиций саней',timeout=30000)
        if archive:expect(box.locator('h3')).to_contain_text('Архив')
        else:expect(box.locator('h3')).not_to_contain_text('Архив')
        assert requests.count(SEASON)==1,requests
        before=page.evaluate(f'localStorage.getItem({PREF!r})')
        box.locator('input[type=checkbox]').uncheck();expect(page.locator('.seasonal-map-icon')).to_have_count(0)
        assert page.evaluate(f'localStorage.getItem({PREF!r})')==before
        close_panel(page);page.get_by_role('combobox',name='Регион',exact=True).select_option('chernarus');layers(page)
        expect(box).to_have_count(0);expect(page.locator('.seasonal-map-icon')).to_have_count(0)
        assert requests.count(SEASON)==1 and not errors,errors
        print(f'{region}: {tree}/{sleigh} configured points, shared override unchanged, region cleared; archive={archive}')
    finally:browser.close()

def unsupported(p):
    browser,context,page,requests,errors=launch(p,320,700)
    try:
        page.goto(BASE+'/map?region=chernarus&mode=cartographic&x=13575&z=6480&zoom=0',wait_until='domcontentloaded')
        expect(page.locator('.coordinate-value')).to_contain_text('13575',timeout=30000)
        layers(page);expect(page.locator('[aria-label="Рождественские события 2026"]')).to_have_count(0)
        close_panel(page);page.get_by_role('combobox',name='Регион',exact=True).select_option('livonia');layers(page)
        expect(page.locator('[aria-label="Рождественские события 2026"]')).to_have_count(0)
        assert SEASON not in requests and not errors
        print('CH/Livonia: seasonal control absent and no seasonal fetch')
    finally:browser.close()

if __name__=='__main__':
    with sync_playwright() as p:
        roads(p,320,700);roads(p,1440,900);season(p,'sakhal',2640.943359,6008.013672,25,38);season(p,'nasdara',3550.564209,4636.858887,22,86,archive=True);unsupported(p)
