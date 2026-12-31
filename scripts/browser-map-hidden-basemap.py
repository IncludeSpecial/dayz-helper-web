"""Regression for lazy schematic overview; fresh synthetic profiles only.
HTTP cache disabled through routing and SW blocked; compare exact destination requests."""
import os,json
from urllib.parse import urlparse,parse_qs
from playwright.sync_api import sync_playwright,expect
BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
ARGS=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']
def info(page):
    if not page.locator('.info-panel').is_visible():
        page.get_by_role('button',name='Данные и легенда карты',exact=True).click()
    expect(page.locator('.info-panel')).to_be_visible(timeout=15000)
def close(page):
    b=page.get_by_role('button',name='Закрыть панель карты')
    if b.is_visible():b.click()
def control(page,name):
    info(page);return page.get_by_role('button',name=name,exact=True)
def camera(page):
    page.get_by_role('button',name='Ссылка на карту',exact=True).click()
    field=page.locator('.share-box input');expect(field).to_be_visible(timeout=15000)
    params=parse_qs(urlparse(field.input_value()).query)
    page.locator('.share-box').get_by_role('button',name='Закрыть',exact=True).click()
    close(page)
    return {k:params[k][0] for k in ['region','mode','x','z','zoom']}
def snap(page):
    return page.evaluate("()=>Object.fromEntries(Object.keys(localStorage).filter(k=>k.startsWith('dayz-map-routes')||k.startsWith('dayz-native-map')||k.startsWith('dayz-map-neutral-cartography')||k.startsWith('dayz-map-cartography')).sort().map(k=>[k,localStorage.getItem(k)]))")
def raster_paths(paths,region):
    return [s for s in paths if s in [f'/maps/{region}.webp',f'/maps/detail/{region}.webp'] or s.startswith(f'/maps/tiles/{region}/satellite/')]
def check(p,w,h):
    b=p.chromium.launch(executable_path=EXE,args=ARGS)
    try:
        c=b.new_context(viewport={'width':w,'height':h},service_workers='block')
        block=set()
        c.route('**/*',lambda route:route.abort() if any(urlparse(route.request.url).path.startswith(f'/maps/tiles/{r}/satellite/') for r in block) else route.continue_())
        page=c.new_page();paths=[];errors=[]
        page.on('request',lambda r:paths.append(urlparse(r.url).path));page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(BASE+'/map?region=livonia&mode=schematic&x=2174&z=7461&zoom=0',wait_until='domcontentloaded')
        expect(page.locator('.coordinate-value')).to_contain_text('2174',timeout=30000)
        expect(page.locator('img.terrain-basemap').first).to_have_attribute('src','/maps/livonia.webp',timeout=30000)
        page.wait_for_function("()=>[...document.querySelectorAll('img.terrain-basemap')].some(i=>i.complete&&i.naturalWidth>0)",timeout=30000)
        before_cam=camera(page);before_prefs=snap(page)
        control(page,'Скрыть подложку').click();expect(control(page,'Показать подложку')).to_be_visible();close(page)
        before_show=len(paths)
        control(page,'Показать подложку').click();close(page)
        expect(page.locator('img.terrain-basemap').first).to_have_attribute('src','/maps/livonia.webp')
        assert '/maps/livonia.webp' not in paths[before_show:]
        assert camera(page)==before_cam and snap(page)==before_prefs
        control(page,'Скрыть подложку').click();close(page)

        # Destination never opened before. Neither overview/detail nor tiles
        # are requested while hidden, even though regular CE data is loading.
        for region in ['chernarus','nasdara']:
            start=len(paths)
            page.get_by_role('combobox',name='Регион',exact=True).select_option(region)
            expect(control(page,'Показать подложку')).to_be_visible();close(page)
            page.wait_for_timeout(800)
            assert not raster_paths(paths[start:],region),(region,raster_paths(paths[start:],region))
            expect(page.locator('img.terrain-basemap')).to_have_count(0)
            if region=='chernarus':
                # Cartography removes raster; switching back to still-hidden
                # schematic must not re-create it until the user shows it.
                page.get_by_role('combobox',name='Вид карты',exact=True).select_option('cartographic')
                expect(page.locator('.native-map')).to_have_attribute('aria-label','Картография: Чернарусь')
                page.get_by_role('combobox',name='Вид карты',exact=True).select_option('schematic')
                expect(control(page,'Показать подложку')).to_be_visible();close(page)
                page.wait_for_timeout(500)
                assert not raster_paths(paths[start:],region)
            # Show after a previously hidden region; explicitly fail tiles and
            # require actual loaded fallback in the current destination.
            block.add(region)
            start=len(paths);before_cam=camera(page);prefs=snap(page)
            control(page,'Показать подложку').click()
            expect(page.get_by_text('Тайлы недоступны;',exact=False)).to_be_visible(timeout=30000)
            page.wait_for_function("(r)=>[...document.querySelectorAll('img.terrain-basemap')].some(i=>i.getAttribute('src')===('/maps/'+r+'.webp')&&i.complete&&i.naturalWidth>0&&getComputedStyle(i).opacity==='1')",arg=region,timeout=30000)
            assert f'/maps/{region}.webp' in raster_paths(paths[start:],region)
            close(page);assert camera(page)==before_cam;assert snap(page)==prefs
            control(page,'Скрыть подложку').click();close(page)
            block.discard(region)
        assert not errors,errors
        print(f'{w}x{h}: hidden fresh destinations no raster requests; fallback lazy Show with blocked tiles, mode and camera/prefs intact')
    finally:b.close()
if __name__=='__main__':
    with sync_playwright() as p:check(p,320,700);check(p,390,844)
