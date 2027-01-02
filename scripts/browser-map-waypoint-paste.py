"""One exact text waypoint can navigate without importing a route.

Only explicitly initiated paste using a synthetic, fresh browser profile.
Run against the integrated production build.
"""
import json
import os
import tempfile
import runpy
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

h=runpy.run_path(str(Path(__file__).with_name('browser-map-coordinate-zoom.py')))
# Make the route-copy producer part of this fixture, including a kilometre
# fraction, grouping NBSP at just under 1000m, and coincident points.
POINTS=[(13391.9,6276.5),(14391.8,6276.5),(13157.3,6276.5),(13157.3,6276.5)]
route=json.loads(h['SEED'][h['ROUTES']])
route['draft']['points']=[{'x':x,'z':z} for x,z in POINTS]
h['SEED'][h['ROUTES']]=json.dumps(route,separators=(',',':'),ensure_ascii=False)
BASE=h['BASE'];EXE=h['EXE'];ARGS=h['ARGS'];PROXY=h['PROXY']
panel=h['panel'];coords=h['coords'];camera=h['camera'];saved=h['saved']
edit_marker=h['edit_marker'];marker_kept=h['marker_kept'];ready=h['ready']
seed=h['seed']
FIELD='X / Z (м)'

def form(page):
    panel(page,'Поиск')
    return page.get_by_label(FIELD,exact=True)

def paste(page,field,text,clear=True):
    if clear:field.fill('')
    page.evaluate('(text)=>navigator.clipboard.writeText(text)',text)
    field.click()
    field.press('Control+A')
    field.press('Control+V')

def submit(page,point,text,via_paste=True):
    field=form(page)
    if via_paste:paste(page,field,text)
    else:field.fill(text)
    expect(field).to_have_value(text)
    page.get_by_role('button',name='Перейти',exact=True).click()
    coords(page,point)
    expect(page.locator('.map-scale')).to_have_text('0,5 м/px')
    expect(page.locator('#coordinate-error')).to_have_count(0)
    if page.viewport_size['width']<880:
        expect(page.get_by_role('button',name='Закрыть панель карты',exact=True)).not_to_be_visible()

def invalid(page,raw,via_paste=False):
    before=camera(page,layers=True)
    label=page.locator('.coordinate-value').inner_text()
    field=form(page)
    if via_paste:
        # Start with a valid old value: a rejected multiline clipboard must
        # not leave Enter able to navigate to it.
        field.fill('13418.25 6357.75')
        paste(page,field,raw,clear=False)
        expect(field).to_have_value('')
        expect(page.locator('#coordinate-error')).to_contain_text('одну строку')
    else:field.fill(raw)
    field.press('Enter')
    expect(page.locator('#coordinate-error')).to_be_visible()
    expect(field).to_have_attribute('aria-invalid','true')
    expect(page.locator('.coordinate-value')).to_have_text(label)
    expect(page.locator('.map-scale')).to_have_text('0,5 м/px')
    assert camera(page,layers=True)==before

def preview(page):
    panel(page,'Маршруты')
    details=page.locator('.route-text-preview')
    expect(details).to_be_visible()
    if details.get_attribute('open') is None:details.locator('summary').click()
    return details.locator('textarea').input_value()

def run(page,worker=False):
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    ready(page,'cartographic',1)
    if worker:
        page.wait_for_function("async()=>{const r=await navigator.serviceWorker.ready;return r.active?.state==='activated'}",timeout=60000)
        page.wait_for_timeout(1000)
        page.reload(wait_until='domcontentloaded',timeout=90000)
        page.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
        coords(page,h['START'])
    before=saved(page);url=page.url;initial=camera(page,layers=True)
    text=preview(page);lines=text.splitlines()[5:]
    assert len(lines)==4,lines
    assert lines[0]=='1. X 13391.9 · Z 6276.5 — Начало',lines
    assert '1\u00a0000 м' in lines[1] or '1\u202f000 м' in lines[1],lines
    assert '1,23 км' in lines[2] and 'нет направления' in lines[3],lines
    edit_marker(page)
    page.evaluate("""() => {
      window.__waypointWrites=[];
      for (const name of ['setItem','removeItem','clear']) {
        const original=Storage.prototype[name];
        Object.defineProperty(Storage.prototype,name,{configurable:true,value:function(...args){
          if(this===localStorage) window.__waypointWrites.push([name]);
          return original.apply(this,args)
        }});
      }
    }""")
    # Accepted text is what the other player's #21 route preview emitted.
    for point,line in zip(POINTS,lines):
        submit(page,point,line)
        marker_kept(page)
    submit(page,POINTS[0],'X 13391.9 · Z 6276.5')
    submit(page,(13575,6480),'13575, 6480',False)
    submit(page,(13391.9,6276.5),'13391.9 6276.5',False)
    submit(page,(13575,6480),'13575;6480',False)
    submit(page,POINTS[0],lines[0])
    after=camera(page,layers=True)
    assert after['mode']==initial['mode'] and after['layers']==initial['layers'] and float(after['zoom'])==1
    assert abs(float(after['x'])-POINTS[0][0])<0.6 and abs(float(after['z'])-POINTS[0][1])<0.6,after
    # Malformed direct inputs and literal multi-line paste, including HTML's
    # newline stripping ambiguity for a bare numeric two-line clipboard.
    for text_bad in ['Z 6276.5 · X 13391.9','X 15361 · Z 2','X 13391,9 · Z 6276,5','X 1e-9999 · Z 2','X 13391.9 · Z 6276.5 extra','2. X 13391.9 · Z 6276.5 — Начало','1. X 13391.9 · Z 6276.5 — Начало 90']:
        invalid(page,text_bad)
    invalid(page,text,True)
    invalid(page,'13391.9\n6276.5',True)
    assert preview(page)==text
    marker_kept(page)
    # Named new marker remains a separate active draft too.
    page.get_by_role('button',name='Отменить редактирование',exact=True).click()
    marker=page.locator('.personal-panel .marker-form:visible')
    marker.get_by_label('Название').fill('QA new unsaved')
    marker.get_by_label('X',exact=True).fill('13419.25')
    marker.get_by_label('Z',exact=True).fill('6358.75')
    submit(page,POINTS[1],lines[1])
    panel(page,'Метки')
    expect(marker.get_by_role('heading',name='Новая метка')).to_be_visible()
    expect(marker.get_by_label('Название')).to_have_value('QA new unsaved')
    expect(marker.get_by_label('X',exact=True)).to_have_value('13419.25')
    expect(marker.get_by_label('Z',exact=True)).to_have_value('6358.75')
    assert saved(page)==before,(saved(page),before)
    assert page.evaluate('window.__waypointWrites')==[]
    assert page.url==url
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
    assert not errors,errors
    print(f'{page.viewport_size} worker={worker}: all actual copied waypoint line forms (first, NBSP, decimal km, coincident), explicit X/Z and legacy, negative/full multiline rejection incl Enter, zoom=1, active/named marker + route/URL/storage unchanged',flush=True)

def selected_region(page):
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    url=BASE+'/map?region=livonia&mode=schematic&x=2174&z=7461&zoom=1&layers=poi%3Awater'
    page.goto(url,wait_until='domcontentloaded',timeout=90000)
    coords(page,(2174,7461))
    expect(page.locator('.map-scale')).to_have_text('0,5 м/px',timeout=30000)
    expect(page.locator('.workspace-banner')).to_be_visible(timeout=30000)
    page.wait_for_timeout(800)
    url=page.url  # Nuxt normalizes %3A to : on hydration.
    before=saved(page)
    initial=camera(page,layers=True)
    assert initial['region']=='livonia',initial
    assert float(initial['zoom'])==1,initial
    # The Chernarus coordinate exceeds Livonia's size. Do not select or infer
    # a different map to accommodate that text.
    invalid(page,'1. X 13391.9 · Z 6276.5 — Начало')
    expect(page.locator('.coordinate-value')).to_contain_text('X 2174 · Z 7461')
    valid=(2173.9,7460.7)
    submit(page,valid,'X 2173.9 · Z 7460.7')
    after=camera(page,layers=True)
    assert after['region']=='livonia' and after['mode']=='schematic' and float(after['zoom'])==1,after
    assert page.url==url and saved(page)==before and not errors
    print('390x844 selected Livonia: Chernarus X rejected at 12800 bound, explicit local X/Z accepted with same region/zoom/URL/storage',flush=True)

if __name__=='__main__':
    with sync_playwright() as pw:
        for w,hh in [(320,700),(390,844),(1440,900)]:
            browser=pw.chromium.launch(executable_path=EXE,args=ARGS,proxy=PROXY)
            try:
                ctx=browser.new_context(viewport={'width':w,'height':hh},service_workers='block',ignore_https_errors=bool(PROXY))
                seed(ctx)
                run(ctx.new_page())
            finally:browser.close()
        browser=pw.chromium.launch(executable_path=EXE,args=ARGS,proxy=PROXY)
        try:
            ctx=browser.new_context(viewport={'width':390,'height':844},service_workers='block',ignore_https_errors=bool(PROXY))
            seed(ctx)
            selected_region(ctx.new_page())
        finally:browser.close()
        if os.environ.get('DAYZ_SKIP_ACTIVE_WORKER')!='1' and not PROXY:
            for w,hh in [(320,700),(390,844)]:
                with tempfile.TemporaryDirectory(prefix='dayz-waypoint-paste-') as profile:
                    ctx=pw.chromium.launch_persistent_context(profile,executable_path=EXE,args=ARGS,viewport={'width':w,'height':hh})
                    seed(ctx)
                    try:run(ctx.pages[0],True)
                    finally:ctx.close()
