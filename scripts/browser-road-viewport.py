"""Opt-in browser QA for road-pilot coverage, empty views and fetch failure.
Run against the integrated built app:
DAYZ_BASE_URL=http://127.0.0.1:3100 DAYZ_CHROMIUM=/tmp/chromium python scripts/browser-road-viewport.py
DAYZ_ROAD_EMPTY_X/Z can override the v3 empty fixture if future authentic data covers it.
"""
import json
import os
import re
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright,expect
BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
ROAD_PATTERN=re.compile(r'/maps/data/natural/chernarus-raster-road-pilot-v[0-9]+\.geojson$')
EMPTY_X=int(os.environ.get('DAYZ_ROAD_EMPTY_X','7680'))
EMPTY_Z=int(os.environ.get('DAYZ_ROAD_EMPTY_Z','9000'))
PREF='dayz-map-road-pilot-v1'
LINK='/map?region=chernarus&mode=cartographic&zoom=0&layers=roads%3Araster-pilot%2Cnatural%3Asea'
STATUS='road-pilot-viewport'

def intersects(a,b,box):
    # Independent slab clipping against the actual Leaflet element's dimensions.
    t0,t1=0,1
    for i,(lo,hi) in enumerate([(box[0],box[2]),(box[1],box[3])]):
        d=b[i]-a[i]
        if d==0:
            if not lo<=a[i]<=hi:return False
        else:
            t_enter,t_exit=sorted(((lo-a[i])/d,(hi-a[i])/d))
            t0,t1=max(t0,t_enter),min(t1,t_exit)
            if t0>t1:return False
    return True

def expected_count(page,chains,x,z):
    width,height=page.locator('.native-map').evaluate('(m)=>[m.clientWidth,m.clientHeight]')
    # App scale is 1, 0.71, 0.5, 0.35, 0.25 etc with locale decimals. Only
    # compare exact at zoom 0 or 2 (both integral Leaflet projection scale).
    value=page.locator('.map-scale').inner_text().split()[0].replace(',','.')
    scale=float(value)
    assert scale in (1,0.25),scale
    halfw,halfh=width*scale/2,height*scale/2
    # Leaflet center can round to nearest half source CSS pixel. Require stable
    # expected count across +/- 1 px before exact comparison.
    def calc(epsilon):
        box=(x-halfw-epsilon,z-halfh-epsilon,x+halfw+epsilon,z+halfh+epsilon)
        return sum(any(intersects(a,b,box) for a,b in zip(line,line[1:])) for line in chains)
    low,high=calc(-scale),calc(scale)
    assert low==high,(x,z,width,height,scale,low,high)
    return low

def open_panel(page,label):
    b=page.get_by_role('button',name=label,exact=True)
    if b.get_attribute('aria-expanded')!='true':b.click()
    expect(b).to_have_attribute('aria-expanded','true',timeout=15000)
def layers(page):
    open_panel(page,'Слои и метки')
def close(page):
    b=page.get_by_role('button',name='Закрыть панель карты')
    if b.is_visible():b.click()
def go(page,x,z):
    open_panel(page,'Поиск на карте')
    page.get_by_label('X / Z (м)',exact=True).fill(f'{x} {z}')
    page.get_by_role('button',name='Перейти',exact=True).click()
    expect(page.locator('.coordinate-value')).to_contain_text(str(x))
def data_file(path):
    return json.loads((Path(__file__).resolve().parents[1]/'public'/path.lstrip('/')).read_text())
def assert_count(page,chains,x,z):
    status=page.get_by_test_id(STATUS)
    expect(status).to_be_visible(timeout=30000)
    count=expected_count(page,chains,x,z)
    if count:
        expect(status).to_contain_text(f'Участков пилота в этом окне: {count} из {len(chains)}.')
    else:
        expect(status).to_contain_text('В этом окне нет участков пилота.')
    expect(page.get_by_text(f'Пилот загружен · всего участков: {len(chains)}.')).to_be_visible()
    return count

def run(p,w,h):
    browser=p.chromium.launch(executable_path=EXE,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'])
    try:
        # Seed false in a synthetic fresh profile to detect link override leaks.
        ctx=browser.new_context(viewport={'width':w,'height':h},service_workers='block')
        ctx.add_init_script(f"try {{localStorage.setItem('{PREF}','false')}} catch {{}}")
        page=ctx.new_page();requests=[];errors=[]
        page.on('request',lambda r:requests.append(urlparse(r.url).path));page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(BASE+LINK+'&x=13575&z=6480',wait_until='domcontentloaded')
        expect(page.locator('.coordinate-value')).to_contain_text('13575',timeout=30000)
        layers(page);expect(page.get_by_test_id(STATUS)).to_be_visible(timeout=30000)
        road=next(path for path in requests if ROAD_PATTERN.search(path))
        chains=[f['geometry']['coordinates'] for f in data_file(road)['features']]
        assert assert_count(page,chains,13575,6480)>0

        # Actual zoom changes recompute coverage, no stale count with unchanged layer.
        close(page)
        for _ in range(8):
            if re.search(r'0[,.]25',page.locator('.map-scale').inner_text()):break
            page.locator('.leaflet-control-zoom-in').click();page.wait_for_timeout(350)
        expect(page.locator('.map-scale')).to_contain_text(re.compile(r'0[,.]25'))
        layers(page);assert_count(page,chains,13575,6480)

        # Explicit coordinate pan back to zoom 0, central empty, then north and resize.
        go(page,EMPTY_X,EMPTY_Z);layers(page)
        assert assert_count(page,chains,EMPTY_X,EMPTY_Z)==0
        expect(page.get_by_role('button',name='К району пилота')).to_be_visible()
        expect(page.get_by_text('Трассировка недоступна.')).to_have_count(0)
        go(page,7511,7541);layers(page);assert assert_count(page,chains,7511,7541)>0
        go(page,6364,12709);layers(page);assert assert_count(page,chains,6364,12709)>0
        page.set_viewport_size({'width':390 if w==320 else 320,'height':844 if h==700 else 700})
        page.wait_for_timeout(250)
        assert assert_count(page,chains,6364,12709)>0
        assert page.evaluate(f'localStorage.getItem({PREF!r})')=='false'
        assert requests.count(road)==1,requests
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
        assert not errors,errors
        ctx.close()

        # Block only the actual road data asset: loading failure != uncovered view.
        ctx=browser.new_context(viewport={'width':w,'height':h},service_workers='block')
        ctx.add_init_script(f"try {{localStorage.setItem('{PREF}','false')}} catch {{}}")
        page=ctx.new_page();errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.route('**'+road,lambda route:route.abort())
        page.goto(BASE+LINK+'&x=13575&z=6480',wait_until='domcontentloaded')
        expect(page.locator('.coordinate-value')).to_contain_text('13575',timeout=30000)
        layers(page);expect(page.get_by_role('button',name='Повторить дороги')).to_be_visible(timeout=30000)
        expect(page.get_by_test_id(STATUS)).to_have_count(0)
        page.unroute('**'+road)
        page.get_by_role('button',name='Повторить дороги').click()
        expect(page.get_by_test_id(STATUS)).to_be_visible(timeout=30000)
        assert assert_count(page,chains,13575,6480)>0
        assert page.evaluate(f'localStorage.getItem({PREF!r})')=='false'
        assert not errors,errors
        ctx.close()
        print(f'{w}x{h}: coverage, zoom/pan/resize, empty view, blocked asset/retry and shared preferences pass')
    finally:browser.close()

if __name__=='__main__':
    with sync_playwright() as p:
        run(p,320,700);run(p,390,844)
