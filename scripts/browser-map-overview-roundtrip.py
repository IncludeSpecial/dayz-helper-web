"""Regression for a cold Chernarus overview -> details -> same basic overview.
Run against the integrated production build. With DAYZ_EXPECT_BASELINE=1, only
reproduce the old full download on the first round trip (supports live HTTPS).
All preferences and personal data are synthetic, local to browser test profiles.
"""
import json
import os
import tempfile
from urllib.parse import parse_qs, urlparse
from playwright.sync_api import sync_playwright, expect, Error

BASE = os.environ.get('DAYZ_BASE_URL', 'http://127.0.0.1:3100').rstrip('/')
EXE = os.environ.get('DAYZ_CHROMIUM', '/tmp/chromium')
ARGS = ['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu']
PROXY = {'server': os.environ['HTTPS_PROXY']} if BASE.startswith('https') and 'HTTPS_PROXY' in os.environ else None
FULL = '/maps/data/chernarus.json'
OVERVIEW = '/maps/data/chernarus-overview-v1.json'
MANIFEST = '/maps/vector/manifest.json'
SHARDS = '/maps/vector/chernarus/'
STATUS = 'point-overview-status'
PREF = 'dayz-map-neutral-cartography-v1'
LOCAL = 'dayz-map-layers:chernarus'
MARKS = 'dayz-native-map-v2:chernarus'
ROUTES = 'dayz-map-routes-v1:chernarus'
FIXTURE = {
    MARKS: json.dumps({'extent': {'width': 15360, 'height': 15360}, 'markers': [
        {'id': 'qa-marker', 'label': 'QA', 'x': 5000, 'y': 5001}]}),
    ROUTES: json.dumps({'routes': [{'id': 'qa-route', 'name': 'QA', 'points': [
        {'x': 5000, 'z': 5001}, {'x': 5020, 'z': 5001}]}],
        'draft': {'id': None, 'name': '', 'points': []}})
}
def listen(page):
    req, err = [], []
    page.on('request', lambda r: req.append(urlparse(r.url).path))
    page.on('pageerror', lambda e: err.append(str(e)))
    return req, err

def fresh(p, w, h):
    browser = p.chromium.launch(executable_path=EXE, args=ARGS, proxy=PROXY)
    ctx = browser.new_context(viewport={'width': w, 'height': h}, service_workers='block',
                              ignore_https_errors=bool(PROXY))
    page = ctx.new_page()
    return browser, ctx, page

def saved(page):
    return page.evaluate("""keys=>Object.fromEntries(keys.map(k=>[k,localStorage.getItem(k)]))""",
                         [PREF, LOCAL, MARKS, ROUTES])

def open_layers(page):
    button = page.get_by_role('button', name='Слои и метки', exact=True)
    if button.get_attribute('aria-expanded') != 'true':
        button.click()

def close_panel(page):
    button = page.get_by_role('button', name='Закрыть панель карты')
    if button.is_visible():
        button.click()

def camera(page):
    # The selected-coordinate strip is not the current Leaflet center.
    page.get_by_role('button', name='Ссылка на карту', exact=True).click()
    field = page.locator('.share-box input')
    expect(field).to_be_visible(timeout=15000)
    url = field.input_value()
    assert 'layers=' not in url
    params = parse_qs(urlparse(url).query)
    page.locator('.share-box').get_by_role('button', name='Закрыть', exact=True).click()
    close_panel(page)
    return url, {k: params[k][0] for k in ('region', 'mode', 'x', 'z', 'zoom')}

def snapshot(page):
    # Compare both point count and visible icon composition; coordinates are
    # read through a separately opened camera-only share link, not the DOM selection.
    page.wait_for_timeout(350)
    status = page.locator('.object-layer-panel p').filter(has_text='объектов в области просмотра')
    expect(status).to_have_count(1)
    return {
        'scale': page.locator('.map-scale').inner_text().strip(),
        'status': status.text_content().strip(),
        'icons': page.locator('.dayz-poi-icon').evaluate_all(
            "(els)=>els.map(el=>[el.title||'',el.textContent||'',el.className]).map(x=>JSON.stringify(x)).sort()")
    }

def cold(page, req, w, seed=True):
    if seed:
        # Seed once for this synthetic profile before opening the map.
        page.goto(BASE+'/', wait_until='domcontentloaded', timeout=90000)
        page.evaluate("o=>Object.entries(o).forEach(([k,v])=>localStorage.setItem(k,v))", FIXTURE)
    page.goto(BASE+'/map', wait_until='domcontentloaded', timeout=90000)
    expect(page.locator('.dayz-poi-icon').first).to_be_visible(timeout=90000)
    expect(page.locator('.dayz-poi-icon')).to_have_count(33 if w==320 else 51, timeout=30000)
    expect(page.get_by_test_id(STATUS)).to_have_count(1)
    assert req.count(OVERVIEW)==1 and FULL not in req and MANIFEST not in req, req

def focus_area(page):
    page.get_by_role('button', name='Поиск на карте', exact=True).click()
    page.locator('.search-panel input[type=search]').first.fill('Солнечный')
    result = page.locator('[data-search-group="area"] .marker-focus').first
    expect(result).to_contain_text('X 13481.7 · Z 6116.1',timeout=30000)
    result.click()
    expect(page.locator('.leaflet-popup-content')).to_contain_text('Ориентир группы спавна')
    page.locator('.leaflet-popup-close-button').click()
    expect(page.get_by_test_id(STATUS)).to_have_count(0, timeout=30000)
    expect(page.locator('.map-scale')).to_have_text('1 м/px',timeout=10000)

def zoom_out(page):
    # Leaflet configured zoomDelta=.5; animations need a pause between clicks.
    for _ in range(8):
        page.locator('.leaflet-control-zoom-out').click()
        page.wait_for_timeout(400)
    expect(page.locator('.map-scale')).to_have_text('16 м/px',timeout=10000)

def verify_return(page, req, before, previous_center):
    expect(page.get_by_test_id(STATUS)).to_have_count(1,timeout=30000)
    assert req.count(OVERVIEW)==1 and req.count(MANIFEST)==1 and FULL not in req,req
    view = snapshot(page)
    url,center = camera(page)
    assert center['zoom']=='-4' and center['region']==previous_center['region'] and center['mode']==previous_center['mode'],center
    # Leaflet's own pixel alignment can shift the center slightly at this scale.
    assert all(abs(float(center[k])-float(previous_center[k]))<=32 for k in ('x','z')),(previous_center,center)
    assert saved(page)==before,(saved(page),before)
    return url,view

def compare_fresh(p, w, h, url, view, before):
    browser,ctx,page=fresh(p,w,h)
    req,err=listen(page)
    try:
        # Match the actual saved base/category preset, including the independent
        # cartographic mode state. Initial camera is the measured share URL.
        ctx.add_init_script(script="Object.entries("+json.dumps({k:v for k,v in before.items() if v is not None})+").forEach(([k,v])=>localStorage.setItem(k,v))")
        page.goto(url,wait_until='domcontentloaded',timeout=90000)
        expect(page.get_by_test_id(STATUS)).to_have_count(1,timeout=30000)
        expect(page.locator('.map-scale')).to_have_text(view['scale'],timeout=30000)
        expect(page.locator('.dayz-poi-icon').first).to_be_visible(timeout=30000)
        assert snapshot(page)==view,(snapshot(page),view)
        assert req.count(OVERVIEW)==1 and FULL not in req and not err,(req,err)
    finally:
        browser.close()

def roundtrip(p,w,h,baseline=False,worker=False):
    browser=None;profile=None
    if worker:
        profile=tempfile.TemporaryDirectory(prefix='dayz-overview-roundtrip-worker-')
        def start():
            return p.chromium.launch_persistent_context(profile.name, executable_path=EXE,
                  args=ARGS, viewport={'width':w,'height':h},proxy=PROXY,ignore_https_errors=bool(PROXY))
        ctx=start();page=ctx.pages[0]
        try:
            page.goto(BASE+'/',wait_until='domcontentloaded')
            page.wait_for_function("async()=>{const r=await navigator.serviceWorker.ready;return r.active?.state==='activated'}",timeout=60000)
            page.wait_for_timeout(2000)
            page.reload(wait_until='domcontentloaded')
            page.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
            page.evaluate("o=>Object.entries(o).forEach(([k,v])=>localStorage.setItem(k,v))",FIXTURE)
        finally:ctx.close()
        ctx=start();page=ctx.pages[0]
    else:
        browser,ctx,page=fresh(p,w,h)
    req,err=listen(page)
    try:
        cold(page,req,w,seed=not worker)
        if worker:page.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
        before=saved(page)
        for turn in range(1 if baseline else 2):
            focus_area(page)
            assert req.count(MANIFEST)==1 and FULL not in req and any(path.startswith(SHARDS) for path in req),req
            _,previous_center=camera(page)
            zoom_out(page)
            if baseline:
                page.wait_for_function("""path=>performance.getEntriesByType('resource').some(r=>new URL(r.name).pathname===path)""",arg=FULL,timeout=30000)
                measurements=page.evaluate("""path=>performance.getEntriesByType('resource').filter(r=>new URL(r.name).pathname===path).map(r=>({transfer:r.transferSize,encoded:r.encodedBodySize,decoded:r.decodedBodySize}))""",FULL)
                assert req.count(FULL)==1 and req.count(OVERVIEW)==1,req
                print(f'{w}x{h} BASELINE detail -> overview causes full request; resource timing {measurements}',flush=True)
                return
            url,view=verify_return(page,req,before,previous_center)
            if turn==0 and not worker:compare_fresh(p,w,h,url,view,before)
        # Nonbasic category genuinely needs the full file, once; no repeated
        # download if the user browses afterwards.
        open_layers(page)
        page.locator('input[value="industrial"]').check()
        expect(page.get_by_test_id(STATUS)).to_have_count(0,timeout=30000)
        assert req.count(FULL)==1 and req.count(OVERVIEW)==1 and not err,(req,err)
        print(f'{w}x{h} worker={worker}: two overview/detail round trips, matching basic view, camera and saved prefs; nonbasic escalation once',flush=True)
    finally:
        ctx.close()
        if browser:browser.close()
        if profile:profile.cleanup()

def delayed(p):
    browser,ctx,page=fresh(p,390,844)
    req,err=listen(page);held=[]
    try:
        cold(page,req,390)
        before=saved(page)
        focus_area(page)
        # Move to uncached distant shards from the successful detail state.
        page.route('**'+SHARDS+'**',lambda route:held.append(route))
        page.get_by_role('button',name='Поиск на карте',exact=True).click()
        page.get_by_label('X / Z (м)',exact=True).fill('5500 5500')
        page.get_by_role('button',name='Перейти',exact=True).click()
        expect(page.locator('.coordinate-value')).to_contain_text('5500')
        for _ in range(60):
            if held:break
            page.wait_for_timeout(100)
        assert held,req
        # The in-flight detail request cannot replace the restored overview.
        zoom_out(page)
        expect(page.get_by_test_id(STATUS)).to_have_count(1,timeout=30000)
        for route in held:
            try:route.continue_()
            except Error:pass
        page.unroute('**'+SHARDS+'**')
        page.wait_for_timeout(1000)
        expect(page.get_by_test_id(STATUS)).to_have_count(1)
        assert FULL not in req and req.count(OVERVIEW)==1 and saved(page)==before and not err,(req,err)
        print('Delayed detail shard aborted on zoom-out; no stale results or full fallback',flush=True)
    finally:browser.close()

if __name__=='__main__':
    baseline=os.environ.get('DAYZ_EXPECT_BASELINE')=='1'
    with sync_playwright() as p:
        for w,h in [(320,700),(390,844)]:
            roundtrip(p,w,h,baseline=baseline)
        if not baseline:
            delayed(p)
            for w,h in [(320,700),(390,844)]:roundtrip(p,w,h,worker=True)
