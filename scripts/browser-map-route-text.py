"""Current route draft text with explicit clipboard copy and manual fallback.

Run against the production output using fresh synthetic browser profiles.
No requests to real route/marker data and no external sharing.
"""
import json
import os
import tempfile
from playwright.sync_api import sync_playwright,expect
BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
ARGS=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']
PROXY={'server':os.environ['HTTPS_PROXY']} if BASE.startswith('https') and 'HTTPS_PROXY' in os.environ else None
URL=BASE+'/map?region=chernarus&mode=cartographic&x=13575&z=6480&zoom=0'
KEY='dayz-map-routes-v1:chernarus'
MARK='dayz-native-map-v2:chernarus'
PRESET='dayz-map-layers:chernarus'
A={'x':13575.25,'z':6480.5}
B={'x':13675.25,'z':6480.5}
C={'x':13675.5,'z':6480.5}
DRAFT=[A,B,C,C]
NAME='QA текущий черновик'
ID='synthetic-private-route-id'
SEED={KEY:json.dumps({'routes':[{'id':ID,'name':'QA сохранённый иной маршрут','points':[A,B]}],
                      'draft':{'id':ID,'name':NAME,'points':DRAFT}},ensure_ascii=False,separators=(',',':')),
      MARK:'{"extent":{"width":15360,"height":15360},"markers":[{"id":"qa-marker","label":"QA marker","x":13575,"y":6480}]}',
      PRESET:'["water"]'}
EXPECTED='\n'.join([
  'DayZ Helper — текущий черновик маршрута',
  'Регион: Чернарусь',
  'Название: "'+NAME+'"',
  'Точек: 4 · Общая длина по прямым отрезкам: 100 м',
  'Направления от предыдущей точки по часовой стрелке от севера карты; не показания компаса игрока. Не маршрут по дорогам.',
  '1. X 13575.25 · Z 6480.5 — Начало',
  '2. X 13675.25 · Z 6480.5 — 100 м от предыдущей по прямой · 90° от севера карты',
  '3. X 13675.5 · Z 6480.5 — <1 м от предыдущей по прямой · 90° от севера карты',
  '4. X 13675.5 · Z 6480.5 — 0 м от предыдущей по прямой · нет направления',
])
def seed(ctx):
    ctx.add_init_script('Object.entries('+json.dumps(SEED)+').forEach(([k,v])=>{if(localStorage.getItem(k)===null)localStorage.setItem(k,v)})')
    ctx.grant_permissions(['clipboard-read','clipboard-write'],origin=BASE)
def ready(page):
    page.goto(URL,wait_until='domcontentloaded',timeout=90000)
    hydrated(page)
def hydrated(page):
    expect(page.locator('.native-map.leaflet-container')).to_be_visible(timeout=90000)
    expect(page.locator('.map-scale')).to_have_text('1 м/px',timeout=30000)
    if page.viewport_size['width']<880:
        expect(page.get_by_role('button',name='Закрыть панель карты')).not_to_be_visible(timeout=30000)
def panel(page):
    tab=page.locator('#map-panel .panel-tabs').get_by_role('button',name='Маршруты',exact=True)
    if not tab.is_visible():page.get_by_role('button',name='Поиск на карте',exact=True).click()
    tab.click()
    expect(tab).to_have_attribute('aria-pressed','true')
    expect(page.get_by_label('Название маршрута')).to_have_value(NAME,timeout=30000)
def read_snapshot(page):
    return page.evaluate('Object.fromEntries(Object.keys(localStorage).sort().map(key=>[key,localStorage.getItem(key)]))')
def instrument_storage(page):
    page.evaluate("""() => {
      window.__routeCopyWrites=[];
      for(const name of ['setItem','removeItem','clear']) {
        const original=Storage.prototype[name];
        Object.defineProperty(Storage.prototype,name,{configurable:true,value:function(...args){
          if(this===localStorage) window.__routeCopyWrites.push([name,...args]);
          return original.apply(this,args)
        }});
      }
    }""")
def assert_unchanged(page,before):
    assert read_snapshot(page)==before, 'copy or preview unexpectedly changed storage'
    assert page.evaluate('window.__routeCopyWrites')==[], 'copy or preview attempted local storage write'
def run(page,worker=False,baseline=False):
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    ready(page)
    if worker:
        page.wait_for_function("async()=>{const r=await navigator.serviceWorker.ready;return r.active?.state==='activated'}",timeout=60000)
        page.wait_for_timeout(1000)
        page.reload(wait_until='domcontentloaded',timeout=90000)
        page.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
        hydrated(page)
    panel(page)
    before=read_snapshot(page)
    if baseline:
        expect(page.locator('.route-edit-list li')).to_have_count(4)
        expect(page.get_by_role('button',name='Копировать текст черновика')).to_have_count(0)
        assert before[KEY]==SEED[KEY]
        print('baseline: current draft has visible points but export is saved-only JSON, no readable copy',flush=True)
        return
    instrument_storage(page)
    preview=page.locator('.route-text-preview')
    expect(preview.locator('summary')).to_have_text('Текст текущего черновика')
    expect(preview).not_to_have_attribute('open','')
    button=preview.get_by_role('button',name='Копировать текст черновика',exact=True)
    expect(button).not_to_be_visible()
    page.evaluate("navigator.clipboard.writeText('QA clipboard sentinel')")
    preview.locator('summary').click()
    expect(preview).to_have_attribute('open','')
    txt=preview.get_by_role('textbox',name='Текст маршрута')
    expect(txt).to_have_attribute('readonly','')
    assert txt.evaluate('e=>getComputedStyle(e).fontSize')=='16px'
    # Opening the preview must not copy anything by itself.
    expect(txt).to_have_value(EXPECTED)
    assert page.evaluate('navigator.clipboard.readText()')=='QA clipboard sentinel'
    assert ID not in txt.input_value() and 'QA сохранённый иной маршрут' not in txt.input_value()
    assert_unchanged(page,before)
    assert preview.evaluate("""el=>[el,el.querySelector('textarea'),el.querySelector('button')].every(e=>{
        const r=e.getBoundingClientRect();return r.width>0&&r.left>=-1&&r.right<=innerWidth+1&&e.scrollWidth<=e.clientWidth+1
      })""")
    button.click()
    expect(preview.get_by_role('status')).to_have_text('Текст черновика скопирован.')
    assert page.evaluate('navigator.clipboard.readText()')==EXPECTED
    assert_unchanged(page,before)
    # Force clipboard rejection; the real fallback must remain manual and honest.
    page.evaluate("""() => {
        Object.defineProperty(navigator.clipboard,'writeText',{configurable:true,value:()=>Promise.reject(new DOMException('QA blocked','NotAllowedError'))})
    }""")
    button.click()
    expect(preview.get_by_role('status')).to_have_text('Копирование недоступно. Выделите текст выше и скопируйте вручную.')
    expect(txt).to_have_value(EXPECTED)
    assert txt.evaluate("e=>{e.focus();e.select();return e.selectionStart===0&&e.selectionEnd===e.value.length}")
    assert page.evaluate('navigator.clipboard.readText()')==EXPECTED
    assert_unchanged(page,before)
    page.evaluate("delete navigator.clipboard.writeText")
    # Change current order: the selectable text follows the current list, not
    # the saved route, and stale clipboard-success/failure status is cleared.
    page.get_by_role('button',name='Ниже точка 2',exact=True).click()
    changed=[A,C,B,C]
    page.wait_for_function("([key,p])=>{const x=JSON.parse(localStorage.getItem(key)||'null');return x&&JSON.stringify(x.draft.points)===JSON.stringify(p)}",arg=[KEY,changed],timeout=30000)
    changed_text=EXPECTED.replace('Общая длина по прямым отрезкам: 100 м','Общая длина по прямым отрезкам: 101 м').replace(
      '\n'.join(EXPECTED.split('\n')[-3:]),
      '\n'.join([
       '2. X 13675.5 · Z 6480.5 — 100 м от предыдущей по прямой · 90° от севера карты',
       '3. X 13675.25 · Z 6480.5 — <1 м от предыдущей по прямой · 270° от севера карты',
       '4. X 13675.5 · Z 6480.5 — <1 м от предыдущей по прямой · 90° от севера карты',
      ]))
    expect(txt).to_have_value(changed_text)
    expect(preview.get_by_role('status')).to_have_count(0)
    assert page.evaluate('navigator.clipboard.readText()')==EXPECTED
    after=read_snapshot(page)
    stored=json.loads(after[KEY])
    assert stored['routes']==json.loads(SEED[KEY])['routes']
    assert after[MARK]==before[MARK] and after[PRESET]==before[PRESET]
    page.evaluate('window.__routeCopyWrites=[]')
    button.click()
    expect(preview.get_by_role('status')).to_have_text('Текст черновика скопирован.')
    assert page.evaluate('navigator.clipboard.readText()')==changed_text
    assert_unchanged(page,after)
    # An async clipboard result belonging to earlier draft contents cannot
    # show stale success in a renamed draft. The write is delayed in this
    # synthetic browser only, then resolved after the explicit edit.
    page.evaluate("""() => {
      Object.defineProperty(navigator.clipboard,'writeText',{configurable:true,value:()=>new Promise(resolve=>{window.__finishRouteCopy=resolve})})
    }""")
    button.click()
    expect(button).to_be_disabled()
    new_name='QA переименованный черновик'
    page.get_by_label('Название маршрута').fill(new_name)
    renamed=changed_text.replace(NAME,new_name)
    expect(txt).to_have_value(renamed)
    page.wait_for_function("([key,n])=>JSON.parse(localStorage.getItem(key)).draft.name===n",arg=[KEY,new_name],timeout=30000)
    page.evaluate('window.__finishRouteCopy()')
    expect(button).to_be_enabled()
    expect(preview.get_by_role('status')).to_have_count(0)
    page.evaluate("delete navigator.clipboard.writeText")
    # Simulate quota while editing this local draft. Copy must still work
    # because the user owns the current tab, regardless of autosave failure.
    committed=read_snapshot(page)
    page.evaluate("""key=>{const original=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){
      if(this===localStorage&&k===key)throw new DOMException('synthetic quota','QuotaExceededError');
      return original.call(this,k,v)
    }}""",KEY)
    blocked_name='QA черновик только в этой вкладке'
    page.get_by_label('Название маршрута').fill(blocked_name)
    blocked=renamed.replace(new_name,blocked_name)
    expect(txt).to_have_value(blocked)
    expect(page.get_by_test_id('route-storage-status')).to_contain_text('Черновик не сохранён.',timeout=30000)
    assert read_snapshot(page)==committed
    page.evaluate('window.__routeCopyWrites=[]')
    button.click()
    expect(preview.get_by_role('status')).to_have_text('Текст черновика скопирован.')
    expect(page.get_by_test_id('route-storage-status')).to_contain_text('Черновик не сохранён.')
    assert page.evaluate('navigator.clipboard.readText()')==blocked
    assert_unchanged(page,committed)
    assert page.url==URL
    assert not errors,errors
    print('exact current draft, native clipboard + failure fallback, no automatic copy/storage writes, order update, stale result ignored, quota-blocked copy and unrelated data intact',flush=True)

if __name__=='__main__':
    baseline=os.environ.get('DAYZ_EXPECT_BASELINE')=='1'
    with sync_playwright() as pw:
        for w,h in [(320,700),(390,844),(1440,900)]:
            browser=pw.chromium.launch(executable_path=EXE,args=ARGS,proxy=PROXY)
            try:
                ctx=browser.new_context(viewport={'width':w,'height':h},service_workers='block',ignore_https_errors=bool(PROXY));seed(ctx)
                print(f'{w}x{h}: ',end='',flush=True);run(ctx.new_page(),baseline=baseline)
            finally:browser.close()
        if not baseline and os.environ.get('DAYZ_SKIP_ACTIVE_WORKER')!='1':
            for w,h in [(320,700),(390,844)]:
                with tempfile.TemporaryDirectory(prefix='dayz-route-text-worker-') as profile:
                    ctx=pw.chromium.launch_persistent_context(profile,executable_path=EXE,args=ARGS,proxy=PROXY,ignore_https_errors=bool(PROXY),viewport={'width':w,'height':h});seed(ctx)
                    try:
                        print(f'{w}x{h} active worker: ',end='',flush=True);run(ctx.pages[0],worker=True)
                    finally:ctx.close()
