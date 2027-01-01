"""Cooperating Web Locks integration checks, with synthetic tabs only.

Run against the production build: DAYZ_BASE_URL=http://127.0.0.1:3100
DAYZ_CHROMIUM=/tmp/chromium python -u scripts/browser-map-storage-race.py
"""
import json,os,tempfile
from playwright.sync_api import sync_playwright,expect
BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
URL=BASE+'/map?region=chernarus&mode=cartographic&x=13575&z=6480&zoom=0'
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
MARK='dayz-native-map-v2:chernarus'
ROUTE='dayz-map-routes-v1:chernarus'
ARGS=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']

def panel(page,name):
    t=page.locator('#map-panel .panel-tabs').get_by_role('button',name=name,exact=True)
    if not t.is_visible():
        page.get_by_role('button',name='Поиск на карте',exact=True).click()
    t.click();expect(t).to_have_attribute('aria-pressed','true')
def op(page):
    page.goto(URL,wait_until='domcontentloaded',timeout=90000)
    expect(page.locator('.coordinate-value')).to_contain_text('13575',timeout=90000)
    expect(page.locator('.map-scale')).to_have_text('1 м/px',timeout=30000)
def stored(page,k):
    return json.loads(page.evaluate('k=>localStorage.getItem(k)',k) or 'null')
def marker_form(page):
    panel(page,'Метки')
    return page.locator('.personal-panel .marker-form:visible')
def fill_marker(page,label,xy):
    f=marker_form(page)
    f.get_by_label('Название').fill(label)
    f.get_by_label('X',exact=True).fill(str(xy[0]));f.get_by_label('Z',exact=True).fill(str(xy[1]))
    return f
def lock(gate,key):
    assert gate.evaluate('()=>!!navigator.locks'), 'Web Locks must be available in this test'
    gate.evaluate("""key=>{window.qaHeld=false;navigator.locks.request(key,()=>new Promise(resolve=>{window.qaHeld=true;window.qaRelease=resolve}))}""",key)
    gate.wait_for_function('window.qaHeld===true',timeout=15000)
def wait_pending(gate,key,n):
    gate.wait_for_function("""([key,n])=>navigator.locks.query().then(s=>s.pending.filter(p=>p.name===key).length>=n)""",arg=[key,n],timeout=15000)
def unlock(gate):
    gate.evaluate('()=>window.qaRelease?.()')
def names(page):
    return [m['label'] for m in (stored(page,MARK) or {'markers':[]})['markers']]
def trial(ctx,w,worker):
    gate=ctx.new_page();a=ctx.new_page();b=ctx.new_page()
    for page in [gate,a,b]:op(page)
    if worker:
        for page in [gate,a,b]:page.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
    assert not names(a)
    fa=fill_marker(a,'QA concurrent A',(13391.9,6276.5));fb=fill_marker(b,'QA concurrent B',(13213.5,6894))
    lock(gate,MARK)
    try:
        fa.get_by_role('button',name='Добавить метку',exact=True).click()
        wait_pending(gate,MARK,1)
        fb.get_by_role('button',name='Добавить метку',exact=True).click()
        wait_pending(gate,MARK,2)
        assert not names(gate), 'neither action has acquired the lock'
    finally:unlock(gate)
    expect(a.locator('.panel-notice')).to_contain_text('Метка добавлена.',timeout=30000)
    expect(b.get_by_test_id('marker-storage-status')).to_contain_text('другой вкладке',timeout=30000)
    expect(fb.get_by_label('Название')).to_have_value('QA concurrent B')
    expect(fb.get_by_label('X',exact=True)).to_have_value('13213.5')
    expect(fb.get_by_label('Z',exact=True)).to_have_value('6894')
    assert names(gate)==['QA concurrent A']
    b.get_by_role('button',name='Обновить сохранённые метки',exact=True).click()
    expect(fb.get_by_label('Название')).to_have_value('QA concurrent B')
    fb.get_by_role('button',name='Добавить метку',exact=True).click()
    expect(b.locator('.panel-notice')).to_contain_text('Метка добавлена.',timeout=30000)
    assert names(gate)==['QA concurrent A','QA concurrent B']
    c=ctx.new_page();op(c);marker_form(c)
    expect(c.locator('.personal-panel:visible .marker-list')).to_contain_text('QA concurrent A')
    expect(c.locator('.personal-panel:visible .marker-list')).to_contain_text('QA concurrent B')
    # Hold the actual route key, let both tabs try autosaving independent drafts.
    # No saved route exists; name-only draft still must not overwrite a newer draft.
    panel(a,'Маршруты');panel(b,'Маршруты')
    lock(gate,ROUTE)
    try:
        a.get_by_label('Название маршрута').fill('QA route A')
        wait_pending(gate,ROUTE,1)
        b.get_by_label('Название маршрута').fill('QA route B')
        wait_pending(gate,ROUTE,2)
        assert not (stored(gate,ROUTE) or {}).get('draft',{}).get('name')
    finally:unlock(gate)
    gate.wait_for_function("(key)=>JSON.parse(localStorage.getItem(key)||'null')?.draft?.name==='QA route A'",arg=ROUTE,timeout=30000)
    expect(b.get_by_test_id('route-storage-conflict')).to_be_visible(timeout=30000)
    expect(b.get_by_label('Название маршрута')).to_have_value('QA route B')
    expect(b.locator('.personal-panel:visible')).not_to_contain_text('Черновик сохранён автоматически')
    assert stored(gate,ROUTE)['draft']['name']=='QA route A'
    print(f'{w} worker={worker}: actual Web Locks first-writer wins; losing marker/draft preserved; explicit marker refresh/retry, exact third-tab reader, no false autosave',flush=True)

def fallback_trial(ctx):
    # Simulate browsers without Web Locks and suppress storage notifications
    # before the app loads. Sequential stale writes must still be rejected.
    ctx.add_init_script("""Object.defineProperty(navigator,'locks',{value:undefined,configurable:true});
      window.addEventListener('storage',event=>event.stopImmediatePropagation(),true)""")
    a=ctx.new_page();b=ctx.new_page()
    for page in [a,b]:op(page)
    assert a.evaluate('()=>navigator.locks===undefined')
    fa=fill_marker(a,'QA fallback A',(13391.9,6276.5));fb=fill_marker(b,'QA fallback B',(13213.5,6894))
    fa.get_by_role('button',name='Добавить метку',exact=True).click()
    expect(a.locator('.panel-notice')).to_contain_text('Метка добавлена.',timeout=30000)
    fb.get_by_role('button',name='Добавить метку',exact=True).click()
    expect(b.get_by_test_id('marker-storage-status')).to_contain_text('другой вкладке',timeout=30000)
    assert names(a)==['QA fallback A']
    expect(fb.get_by_label('Название')).to_have_value('QA fallback B')
    panel(a,'Маршруты');panel(b,'Маршруты')
    a.get_by_label('Название маршрута').fill('QA fallback draft A')
    a.wait_for_function("(key)=>JSON.parse(localStorage.getItem(key)||'null')?.draft?.name==='QA fallback draft A'",arg=ROUTE,timeout=30000)
    b.get_by_label('Название маршрута').fill('QA fallback draft B')
    expect(b.get_by_test_id('route-storage-conflict')).to_be_visible(timeout=30000)
    assert stored(a,ROUTE)['draft']['name']=='QA fallback draft A'
    expect(b.get_by_label('Название маршрута')).to_have_value('QA fallback draft B')
    expect(b.locator('.personal-panel:visible')).not_to_contain_text('Черновик сохранён автоматически')
    print('390 fallback without Web Locks/storage events: ordered stale marker and route writes rejected, draft retained',flush=True)

with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=EXE,args=ARGS)
    try:
        for w,h in [(320,700),(390,844)]:
            ctx=browser.new_context(viewport={'width':w,'height':h},service_workers='block')
            try:trial(ctx,w,False)
            finally:ctx.close()
        ctx=browser.new_context(viewport={'width':390,'height':844},service_workers='block')
        try:fallback_trial(ctx)
        finally:ctx.close()
    finally:browser.close()
    for w,h in [(320,700),(390,844)]:
        with tempfile.TemporaryDirectory(prefix='dayz-storage-race-') as profile:
            ctx=p.chromium.launch_persistent_context(profile,executable_path=EXE,args=ARGS,viewport={'width':w,'height':h})
            try:
                prime=ctx.pages[0];op(prime)
                prime.wait_for_function("async()=>{const r=await navigator.serviceWorker.ready;return r.active?.state==='activated'}",timeout=60000)
                prime.wait_for_timeout(1000);prime.reload(wait_until='domcontentloaded')
                prime.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
                trial(ctx,w,True)
            finally:ctx.close()
