"""Route leg display: exact fractional coordinates, previous-point origin, local-only.
Run against the integrated production build; optional baseline reproduces missing bearings.
"""
import json
import os
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
ARGS=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']
PROXY={'server':os.environ['HTTPS_PROXY']} if BASE.startswith('https') and 'HTTPS_PROXY' in os.environ else None
URL=BASE+'/map?region=chernarus&mode=cartographic&x=13575&z=6480&zoom=0'
KEY='dayz-map-routes-v1:chernarus'
A={'x':13575.25,'z':6480.5}
B={'x':13675.25,'z':6480.5}
C={'x':13675.25,'z':6580.5}
D={'x':13675.5,'z':6580.5}
MARK='dayz-native-map-v2:chernarus'
PRESET='dayz-map-layers:chernarus'
LABEL='QA bearings'
ID='qa-bearing'
OLD=[A,B,C,C]
SEED={KEY:json.dumps({'routes':[{'id':ID,'name':LABEL,'points':OLD}],'draft':{'id':ID,'name':LABEL,'points':OLD}},separators=(',',':')),
      MARK:'{"extent":{"width":15360,"height":15360},"markers":[{"id":"qa-marker","label":"QA marker","x":13575,"y":6480}]}', PRESET:'["water"]'}

def saved(page,key=KEY):return page.evaluate('k=>localStorage.getItem(k)',key)
def waitdraft(page,points):
    page.wait_for_function("([key,p])=>{const x=JSON.parse(localStorage.getItem(key)||'null');return x&&JSON.stringify(x.draft.points)===JSON.stringify(p)}",arg=[KEY,points],timeout=30000)
def seed(ctx):ctx.add_init_script('Object.entries('+json.dumps(SEED)+').forEach(([k,v])=>{if(localStorage.getItem(k)===null)localStorage.setItem(k,v)})')
def ready(page):
    page.goto(URL,wait_until='domcontentloaded',timeout=90000)
    expect(page.locator('.native-map.leaflet-container')).to_be_visible(timeout=90000)
    if page.viewport_size['width']<880:
        expect(page.get_by_role('button',name='Закрыть панель карты')).not_to_be_visible(timeout=30000)
    expect(page.locator('.coordinate-value')).to_contain_text('13575',timeout=90000)
    expect(page.locator('.map-scale')).to_have_text('1 м/px',timeout=30000)
def panel(page):
    tab=page.locator('#map-panel .panel-tabs').get_by_role('button',name='Маршруты',exact=True)
    if not tab.is_visible():page.get_by_role('button',name='Поиск на карте',exact=True).click()
    tab.click();expect(tab).to_have_attribute('aria-pressed','true')
    expect(page.get_by_label('Название маршрута')).to_have_value(LABEL,timeout=30000)
def assert_legs(page,selector,distances,bearings,points):
    rows=page.locator(selector+' li');expect(rows).to_have_count(len(points))
    expect(rows.nth(0)).to_contain_text('Начало')
    expect(rows.nth(0).locator('.route-leg')).to_have_count(0)
    for i,point in enumerate(points):
        x=point['x'];z=point['z']
        expect(rows.nth(i)).to_contain_text(f'X {x} · Z {z}')
        if i:
            bearing=bearings[i-1]
            direction='нет направления' if bearing is None else f'{bearing}° от севера карты'
            expect(rows.nth(i).locator('.route-leg')).to_have_text(f'{distances[i-1]} от предыдущей по прямой · {direction}')
    errors=page.locator(selector).evaluate("""el=>[el,...el.querySelectorAll('li,.route-leg,.marker-focus,.route-point-description')].flatMap(e=>{
      const r=e.getBoundingClientRect();return r.width>0&&(e.scrollWidth>e.clientWidth+1||r.left < -1||r.right>innerWidth+1)?[{tag:e.className,w:e.clientWidth,scroll:e.scrollWidth,left:r.left,right:r.right}]:[];
    })""")
    assert not errors,errors
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
def export(page):
    with page.expect_download(timeout=30000) as captured:page.get_by_role('button',name='Экспорт маршрутов',exact=True).click()
    return json.loads(Path(captured.value.path()).read_bytes())
def show_toolbar(page):
    close=page.get_by_role('button',name='Закрыть панель карты',exact=True)
    if close.is_visible():close.click()
    button=page.get_by_role('button',name='Маршрут',exact=True)
    if button.get_attribute('aria-pressed')!='true':button.click()
    details=page.locator('details.route-points')
    expect(details).to_be_visible(timeout=30000)
    if details.get_attribute('open') is None:details.locator('summary').click()
    expect(details).to_have_attribute('open','')
def run(page,baseline=False,worker=False):
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    ready(page)
    if worker:
        page.wait_for_function("async()=>{const r=await navigator.serviceWorker.ready;return r.active?.state==='activated'}",timeout=60000)
        page.wait_for_timeout(1000);page.reload(wait_until='domcontentloaded',timeout=90000)
        page.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
        expect(page.locator('.native-map.leaflet-container')).to_be_visible(timeout=90000)
        if page.viewport_size['width']<880:
            expect(page.get_by_role('button',name='Закрыть панель карты')).not_to_be_visible(timeout=30000)
        expect(page.locator('.map-scale')).to_have_text('1 м/px',timeout=30000)
    panel(page);initial=saved(page);markers=saved(page,MARK);preset=saved(page,PRESET)
    if baseline:
        expect(page.locator('.route-edit-list li').nth(1)).to_contain_text('100 м от предыдущей')
        expect(page.locator('.route-edit-list li').nth(1)).not_to_contain_text('°')
        show_toolbar(page)
        expect(page.locator('.route-points li').nth(1)).not_to_contain_text('°')
        assert saved(page)==initial
        print('BASELINE missing bearing in both lists',flush=True);return
    expected_dist=['100 м','100 м','0 м'];expected_dir=[90,0,None]
    assert_legs(page,'.route-edit-list',expected_dist,expected_dir,OLD)
    expect(page.locator('.personal-panel:visible')).to_contain_text('по часовой стрелке от севера карты')
    show_toolbar(page);assert_legs(page,'.route-points ol',expected_dist,expected_dir,OLD)
    assert saved(page)==initial, 'reading directions changed stored route'
    panel(page)
    # Reordering uses the new previous point, no remembered heading or current camera.
    page.get_by_role('button',name='Ниже точка 2',exact=True).click()
    reordered=[A,C,B,C];waitdraft(page,reordered)
    assert_legs(page,'.route-edit-list',['141 м','100 м','100 м'],[45,180,0],reordered)
    # Edit point at an exact fractional location, including sub-metre distance.
    page.locator('.route-edit-list li').nth(2).locator('.marker-focus').click()
    f=page.locator('.personal-panel .marker-form:visible')
    f.get_by_label('X',exact=True).fill(str(D['x']));f.get_by_label('Z',exact=True).fill(str(D['z']))
    f.get_by_role('button',name='Обновить точку',exact=True).click()
    edited=[A,C,D,C];waitdraft(page,edited)
    assert_legs(page,'.route-edit-list',['141 м','<1 м','<1 м'],[45,90,270],edited)
    show_toolbar(page);assert_legs(page,'.route-points ol',['141 м','<1 м','<1 м'],[45,90,270],edited)
    # Removing a point updates the joining leg; repeated identical coordinates have no bearing.
    page.get_by_role('button',name='Удалить точку маршрута 3',exact=True).click()
    removed=[A,C,C];waitdraft(page,removed)
    assert_legs(page,'.route-points ol',['141 м','0 м'],[45,None],removed)
    panel(page);assert_legs(page,'.route-edit-list',['141 м','0 м'],[45,None],removed)
    page.get_by_role('button',name='Сохранить маршрут',exact=True).click()
    expect(page.locator('.panel-notice')).to_contain_text('Маршрут сохранён.',timeout=30000)
    assert export(page)=={'format':'dayz-helper-routes','version':1,'region':'chernarus','routes':[{'name':LABEL,'points':removed}]}
    final=saved(page);actual=json.loads(final)
    assert actual=={'routes':[{'id':ID,'name':LABEL,'points':removed}],'draft':{'id':ID,'name':LABEL,'points':removed}}, actual
    page.reload(wait_until='domcontentloaded',timeout=90000)
    expect(page.locator('.native-map.leaflet-container')).to_be_visible(timeout=90000)
    expect(page.locator('.map-scale')).to_have_text('1 м/px',timeout=30000)
    if page.viewport_size['width']<880:
        expect(page.get_by_role('button',name='Закрыть панель карты')).not_to_be_visible(timeout=30000)
    panel(page)
    assert_legs(page,'.route-edit-list',['141 м','0 м'],[45,None],removed)
    assert saved(page)==final and saved(page,MARK)==markers and saved(page,PRESET)==preset
    assert not errors,errors
    print('both lists: exact fractions, cardinal/diagonal/coincident/sub-metre, reorder/edit/remove/save, export and reload; no overflow or other private writes',flush=True)

if __name__=='__main__':
    baseline=os.environ.get('DAYZ_EXPECT_BASELINE')=='1'
    with sync_playwright() as pw:
        # A fresh Chromium process per size avoids the headless runtime's
        # occasional second-context navigation hang after last-context close.
        for w,h in [(320,700),(390,844),(1440,900)]:
            browser=pw.chromium.launch(executable_path=EXE,args=ARGS,proxy=PROXY)
            try:
                ctx=browser.new_context(viewport={'width':w,'height':h},service_workers='block',accept_downloads=True,ignore_https_errors=bool(PROXY));seed(ctx)
                try:
                    print(f'{w}x{h}: ',end='',flush=True);run(ctx.new_page(),baseline=baseline)
                finally:ctx.close()
            finally:browser.close()
        if not baseline and os.environ.get('DAYZ_SKIP_ACTIVE_WORKER')!='1':
            for w,h in [(320,700),(390,844)]:
                with tempfile.TemporaryDirectory(prefix='dayz-route-leg-worker-') as profile:
                    ctx=pw.chromium.launch_persistent_context(profile,executable_path=EXE,args=ARGS,proxy=PROXY,ignore_https_errors=bool(PROXY),viewport={'width':w,'height':h},accept_downloads=True);seed(ctx)
                    try:
                        print(f'{w}x{h} active worker: ',end='',flush=True);run(ctx.pages[0],worker=True)
                    finally:ctx.close()
