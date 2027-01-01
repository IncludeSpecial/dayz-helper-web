"""Route storage integrity against the real application, isolated synthetic profiles.
Tests stale multi-page conflicts, explicit recovery, failed storage writes, retry,
saved-only backups and generation cancellation. Local build recommended for SW.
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
OTHER='dayz-map-routes-v1:livonia'
P1={'x':13391.9,'z':6276.5}
P2={'x':13481.7,'z':6116.1}
P3={'x':13213.5,'z':6894}
P4={'x':13220.1,'z':6900.5}
OLD={'id':'qa-existing','name':'QA existing route','points':[P1,P2]}
ABSENT={'routes':[],'draft':{'id':None,'name':'','points':[]}}
def open_map(page):
    page.goto(URL,wait_until='domcontentloaded',timeout=90000)
    expect(page.locator('.coordinate-value')).to_contain_text('13575',timeout=90000)
    expect(page.locator('.map-scale')).to_have_text('1 м/px',timeout=30000)
    panel(page)
def panel(page):
    tab=page.locator('#map-panel .panel-tabs').get_by_role('button',name='Маршруты',exact=True)
    if not tab.is_visible():page.get_by_role('button',name='Поиск на карте',exact=True).click()
    tab.click();expect(tab).to_have_attribute('aria-pressed','true')
def name(page):return page.get_by_label('Название маршрута')
def form(page):return page.locator('.personal-panel .marker-form:visible')
def listbox(page):return page.locator('.personal-panel:visible .marker-list')
def status(page):return page.get_by_test_id('route-storage-status')
def conflict(page):return page.get_by_test_id('route-storage-conflict')
def recovery(page):return page.get_by_test_id('route-storage-recovery')
def assert_banner_fit(page):
    # The existing map is mobile-first; inspect the actual visible status
    # banners and button bounds, not just document-level width.
    overflow=page.evaluate("""()=>[...document.querySelectorAll('[data-testid^="route-storage-"]')].filter(e=>e.getClientRects().length&&getComputedStyle(e).display!=='none').flatMap(e=>{
      const r=e.getBoundingClientRect();const rs=[r,...[...e.querySelectorAll('button')].map(b=>b.getBoundingClientRect())];
      return rs.some(b=>b.left < -1 || b.right > innerWidth+1)||e.scrollWidth>e.clientWidth+1? [{id:e.dataset.testid,width:e.clientWidth,scroll:e.scrollWidth,right:r.right}]:[]
    })""")
    assert not overflow,overflow
def saved(page,k=KEY):return page.evaluate('k=>localStorage.getItem(k)',k)
def parsed(page,k=KEY):return json.loads(saved(page,k) or json.dumps(ABSENT))
def notice(page,msg):expect(page.locator('.panel-notice')).to_contain_text(msg,timeout=30000)
def addpoint(page,p):
    f=form(page)
    f.get_by_label('X',exact=True).fill(str(p['x']))
    f.get_by_label('Z',exact=True).fill(str(p['z']))
    f.get_by_role('button',name='Добавить точку',exact=True).click()
def waitdraft(page,label,points,ident=None):
    page.wait_for_function("([key,d])=>{const x=JSON.parse(localStorage.getItem(key)||'null');return x&&JSON.stringify(x.draft)===JSON.stringify(d)}",arg=[KEY,{'id':ident,'name':label,'points':points}],timeout=30000)
def upload(page,label,points):
    data={'format':'dayz-helper-routes','version':1,'region':'chernarus','routes':[{'name':label,'points':points}]}
    page.get_by_label('Импорт сохранённых маршрутов JSON').set_input_files({'name':'qa-route.json','mimeType':'application/json','buffer':json.dumps(data).encode()})
    expect(page.locator('.route-import-preview')).to_be_visible(timeout=30000)
def export(page):
    with page.expect_download(timeout=30000) as captured:page.get_by_role('button',name='Экспорт маршрутов',exact=True).click()
    file=captured.value
    assert file.suggested_filename=='dayz-helper-chernarus-routes.json'
    return json.loads(Path(file.path()).read_bytes())
def retry(page,confirm=False):
    if confirm:page.once('dialog',lambda d:d.accept())
    page.get_by_role('button',name='Повторить сохранение черновика',exact=True).click()
def refresh(page):
    page.get_by_role('button',name='Обновить список маршрутов',exact=True).click()
def addroute(page,label,points):
    name(page).fill(label)
    for p in points:addpoint(page,p)
    waitdraft(page,label,points)
    page.get_by_role('button',name='Сохранить маршрут',exact=True).click()
    notice(page,'Маршрут сохранён.')
def seed(ctx,workspace):
    ctx.add_init_script('const k='+json.dumps(KEY)+';if(!localStorage.getItem(k))localStorage.setItem(k,'+json.dumps(json.dumps(workspace))+')')
def new_context(browser,w,h):
    return browser.new_context(viewport={'width':w,'height':h},service_workers='block',accept_downloads=True,ignore_https_errors=bool(PROXY))
def fresh_page(ctx):p=ctx.new_page();open_map(p);return p
def scenario_two_tabs(ctx):
    a,b=fresh_page(ctx),fresh_page(ctx)
    assert parsed(a)['routes']==[]
    addroute(a,'QA route A',[P1,P2]);rawa=saved(a);ra=parsed(a)['routes'][0]
    expect(conflict(b)).to_be_visible(timeout=30000);assert_banner_fit(b)
    name(b).fill('QA route B');addpoint(b,P3)
    expect(name(b)).to_have_value('QA route B')
    expect(b.locator('.route-edit-list')).to_contain_text('X 13213.5 · Z 6894')
    assert saved(b)==rawa
    expect(b.get_by_role('button',name='Сохранить маршрут',exact=True)).to_be_disabled()
    refresh(b);expect(recovery(b)).to_be_visible();assert_banner_fit(b)
    expect(name(b)).to_have_value('QA route B')
    assert saved(b)==rawa, 'refresh must not replace the other tab draft'
    backup=export(b);assert backup['routes']==[{'name':ra['name'],'points':ra['points']}],backup
    retry(b,True);waitdraft(b,'QA route B',[P3])
    expect(recovery(b)).to_have_count(0)
    addpoint(b,P4);waitdraft(b,'QA route B',[P3,P4])
    b.get_by_role('button',name='Сохранить маршрут',exact=True).click();notice(b,'Маршрут сохранён.')
    assert [r['name'] for r in parsed(b)['routes']]==['QA route A','QA route B']
    c=fresh_page(ctx);expect(listbox(c)).to_contain_text('QA route A');expect(listbox(c)).to_contain_text('QA route B')
    # Other-region key changes don't block a current route write.
    a.evaluate('([k,v])=>localStorage.setItem(k,v)',[OTHER,json.dumps(ABSENT)])
    name(c).fill('QA route B changed')
    waitdraft(c,'QA route B changed',[P3,P4],parsed(c)['routes'][1]['id'])
    expect(conflict(c)).to_have_count(0)
    for p in (a,b,c):p.close()
def scenario_edit_delete_import(ctx):
    # Both tabs open with the same saved route selected and clean.
    seed(ctx,{'routes':[OLD],'draft':{'id':OLD['id'],'name':OLD['name'],'points':OLD['points']}})
    a,b=fresh_page(ctx),fresh_page(ctx)
    # First tab commits a new saved name. Second tab has a different local edit.
    name(a).fill('QA edited by A');waitdraft(a,'QA edited by A',[P1,P2],OLD['id'])
    a.get_by_role('button',name='Сохранить маршрут',exact=True).click();notice(a,'Маршрут сохранён.')
    rawa=saved(a)
    expect(conflict(b)).to_be_visible(timeout=30000);assert_banner_fit(b)
    name(b).fill('QA edited by B');assert saved(b)==rawa
    refresh(b);expect(recovery(b)).to_be_visible();retry(b,True)
    waitdraft(b,'QA edited by B',[P1,P2],None)
    b.get_by_role('button',name='Сохранить маршрут',exact=True).click();notice(b,'Маршрут сохранён.')
    current=parsed(b)
    assert current['routes'][0]['id']==OLD['id'] and current['routes'][0]['name']=='QA edited by A'
    assert current['routes'][1]['id']!=OLD['id'] and current['routes'][1]['name']=='QA edited by B'
    # C has an import preview; B deletes the old route; C cannot resurrect it.
    c=fresh_page(ctx);upload(c,'QA imported',[P3,P4])
    b.once('dialog',lambda d:d.accept())
    b.get_by_role('button',name='Удалить маршрут QA edited by A',exact=True).click();notice(b,'Маршрут удалён.')
    rawb=saved(b)
    expect(conflict(c)).to_be_visible(timeout=30000)
    expect(c.get_by_role('button',name='Добавить маршруты',exact=True)).to_be_disabled()
    assert saved(c)==rawb
    refresh(c);expect(c.locator('.route-import-preview')).to_be_visible()
    expect(recovery(c)).to_have_count(0)
    c.get_by_role('button',name='Добавить маршруты',exact=True).click()
    expect(c.locator('.marker-transfer:visible')).to_contain_text('Добавлено маршрутов: 1.')
    assert [r['name'] for r in parsed(c)['routes']]==['QA edited by B','QA imported']
    # Stale delete is disabled; refresh then retry selected deletion by current ID.
    expect(conflict(b)).to_be_visible(timeout=30000)
    expect(b.get_by_role('button',name='Удалить маршрут QA edited by B',exact=True)).to_be_disabled()
    refresh(b);b.once('dialog',lambda d:d.accept())
    b.get_by_role('button',name='Удалить маршрут QA edited by B',exact=True).click();notice(b,'Маршрут удалён.')
    assert [r['name'] for r in parsed(b)['routes']]==['QA imported']
    assert export(b)['routes']==[{'name':'QA imported','points':[P3,P4]}]
    for p in (a,b,c):p.close()
def scenario_autosaved_draft_conflict(ctx):
    a=fresh_page(ctx)
    name(a).fill('QA autosaved local');addpoint(a,P1)
    waitdraft(a,'QA autosaved local',[P1])
    expect(status(a)).to_contain_text('Черновик сохранён автоматически')
    b=fresh_page(ctx)
    expect(name(b)).to_have_value('QA autosaved local')
    b.once('dialog',lambda d:d.accept())
    b.get_by_role('button',name='Новый черновик',exact=True).click()
    name(b).fill('QA other draft');addpoint(b,P2)
    waitdraft(b,'QA other draft',[P2])
    rawb=saved(b)
    expect(conflict(a)).to_be_visible(timeout=30000)
    refresh(a);expect(recovery(a)).to_be_visible()
    expect(name(a)).to_have_value('QA autosaved local')
    expect(a.locator('.route-edit-list')).to_contain_text('X 13391.9 · Z 6276.5')
    assert saved(a)==rawb
    retry(a,True);waitdraft(a,'QA autosaved local',[P1])
    expect(recovery(a)).to_have_count(0)
    # B's own autosaved local draft is still present and recovery can explicitly
    # choose the stored draft instead of writing over it.
    expect(conflict(b)).to_be_visible(timeout=30000)
    refresh(b);expect(recovery(b)).to_be_visible();expect(name(b)).to_have_value('QA other draft')
    rawa=saved(b)
    b.once('dialog',lambda d:d.accept())
    b.get_by_role('button',name='Загрузить сохранённый черновик',exact=True).click()
    expect(name(b)).to_have_value('QA autosaved local')
    assert saved(b)==rawa
    for p in (a,b):p.close()
def scenario_generation(ctx):
    p=fresh_page(ctx)
    assert p.evaluate('()=>!!navigator.locks')
    p.evaluate("""key=>{void navigator.locks.request(key,()=>new Promise(resolve=>window.__qaUnlock=()=>{delete window.__qaUnlock;resolve()}))}""",KEY)
    p.wait_for_function('typeof window.__qaUnlock==="function"',timeout=30000)
    try:
        raw=saved(p);rawother=saved(p,OTHER)
        name(p).fill('QA first');addpoint(p,P1);name(p).fill('QA latest')
        expect(status(p)).to_contain_text('Сохранение')
        assert saved(p)==raw
        # The old queued write must be cancelled even for A→B→A.
        p.get_by_role('combobox',name='Регион',exact=True).select_option('livonia')
        expect(p.get_by_role('combobox',name='Регион',exact=True)).to_have_value('livonia')
        expect(name(p)).to_have_value('')
        p.get_by_role('combobox',name='Регион',exact=True).select_option('chernarus')
        expect(name(p)).to_have_value('QA latest')
        assert saved(p)==raw and saved(p,OTHER)==rawother
    finally:
        p.evaluate('()=>window.__qaUnlock?.()')
    p.wait_for_function('navigator.locks.query().then(s=>!s.held.some(l=>l.name==="dayz-map-routes-v1:chernarus")&&!s.pending.some(l=>l.name==="dayz-map-routes-v1:chernarus"))',timeout=30000)
    assert saved(p)==raw
    retry(p);waitdraft(p,'QA latest',[P1]);expect(status(p)).to_contain_text('Черновик сохранён автоматически')
    # Several edits while one lock is delayed: only the current draft may
    # show a durable-success status, and final bytes include every latest edit.
    p.evaluate("""key=>{void navigator.locks.request(key,()=>new Promise(resolve=>window.__qaUnlock=()=>{delete window.__qaUnlock;resolve()}))}""",KEY)
    p.wait_for_function('typeof window.__qaUnlock==="function"',timeout=30000)
    try:
        name(p).fill('QA newer');addpoint(p,P2);name(p).fill('QA newest')
        expect(status(p)).to_contain_text('Сохранение')
    finally:p.evaluate('()=>window.__qaUnlock?.()')
    waitdraft(p,'QA newest',[P1,P2])
    expect(status(p)).to_contain_text('Черновик сохранён автоматически')
    assert saved(p,OTHER)==rawother
    p.close()

def scenario_unreadable_storage(ctx):
    bad='{"routes":broken'
    ctx.add_init_script('const k='+json.dumps(KEY)+';if(!localStorage.getItem(k))localStorage.setItem(k,'+json.dumps(bad)+')')
    p=fresh_page(ctx)
    expect(status(p)).to_contain_text('Черновик не сохранён.');assert_banner_fit(p)
    name(p).fill('QA retained');addpoint(p,P3)
    expect(status(p)).to_contain_text('Черновик не сохранён.');assert_banner_fit(p)
    assert saved(p)==bad
    refresh(p);notice(p,'Не удалось прочитать сохранённые маршруты.')
    expect(name(p)).to_have_value('QA retained')
    assert saved(p)==bad
    # A legitimate valid snapshot becomes available. Recovery still waits for
    # explicit selection of the local draft; it cannot overwrite blindly.
    replacement={'routes':[OLD],'draft':{'id':OLD['id'],'name':OLD['name'],'points':OLD['points']}}
    raw=json.dumps(replacement)
    p.evaluate('([k,v])=>localStorage.setItem(k,v)',[KEY,raw])
    refresh(p);expect(recovery(p)).to_be_visible();expect(name(p)).to_have_value('QA retained')
    assert saved(p)==raw
    # Change the synthetic stored snapshot during confirm() without a storage
    # event in this page: discarding the local draft must be cancelled.
    newest={'routes':[OLD],'draft':{'id':None,'name':'QA newer external','points':[P2]}}
    rawnew=json.dumps(newest)
    p.evaluate("""([k,v])=>{window.__qaConfirm=window.confirm;window.confirm=()=>{localStorage.setItem(k,v);return true}}""",[KEY,rawnew])
    try:p.get_by_role('button',name='Загрузить сохранённый черновик',exact=True).click()
    finally:p.evaluate('()=>{window.confirm=window.__qaConfirm;delete window.__qaConfirm}')
    expect(conflict(p)).to_be_visible();expect(name(p)).to_have_value('QA retained')
    assert saved(p)==rawnew
    refresh(p);expect(recovery(p)).to_be_visible();retry(p,True);waitdraft(p,'QA retained',[P3])
    assert parsed(p)['routes']==[OLD]
    p.close()

def scenario_postwrite_verification(ctx):
    p=fresh_page(ctx)
    name(p).fill('QA partial');addpoint(p,P1);waitdraft(p,'QA partial',[P1])
    addpoint(p,P2);waitdraft(p,'QA partial',[P1,P2])
    # setItem genuinely succeeds, but a synthetic subsequent read fails.
    # No other application storage keys are affected.
    p.evaluate("""key=>{const originalSet=Storage.prototype.setItem,originalGet=Storage.prototype.getItem;let wrote=false;
      window.__qaRaw=()=>originalGet.call(localStorage,key);
      window.__qaRestoreStorage=()=>{Storage.prototype.setItem=originalSet;Storage.prototype.getItem=originalGet;delete window.__qaRaw;delete window.__qaRestoreStorage};
      Storage.prototype.setItem=function(k,v){const r=originalSet.call(this,k,v);if(this===localStorage&&k===key)wrote=true;return r};
      Storage.prototype.getItem=function(k){if(this===localStorage&&k===key&&wrote)throw new DOMException('synthetic read','SecurityError');return originalGet.call(this,k)}
    }""",KEY)
    try:
        p.get_by_role('button',name='Сохранить маршрут',exact=True).click()
        expect(status(p)).to_contain_text('Запись выполнена, но не удалось проверить');assert_banner_fit(p)
        expect(status(p)).not_to_contain_text('Запись не выполнена')
        actual=p.evaluate('()=>window.__qaRaw()')
        route=json.loads(actual)['routes'][0]
        assert route['name']=='QA partial' and route['points']==[P1,P2]
        expect(p.get_by_role('button',name='Сохранить маршрут',exact=True)).to_be_disabled()
        expect(p.get_by_role('button',name='Экспорт маршрутов',exact=True)).to_be_disabled()
        name(p).fill('QA newer unsaved')
        expect(status(p)).to_contain_text('Запись выполнена, но не удалось проверить');assert_banner_fit(p)
        assert p.evaluate('()=>window.__qaRaw()')==actual
    finally:restore_storage(p)
    refresh(p);expect(recovery(p)).to_be_visible();expect(name(p)).to_have_value('QA newer unsaved')
    retry(p,True);waitdraft(p,'QA newer unsaved',[P1,P2],route['id'])
    assert parsed(p)['routes']==[route]
    # Simulate another (not cooperating) writer observed after our successful
    # setItem. The completed write must not be reported as rejected.
    external={'routes':[route],'draft':{'id':None,'name':'QA external','points':[P4]}}
    rawexternal=json.dumps(external)
    p.evaluate("""([key,external])=>{const original=Storage.prototype.setItem;let once=true;window.__qaRestoreStorage=()=>{Storage.prototype.setItem=original;delete window.__qaRestoreStorage};Storage.prototype.setItem=function(k,v){const r=original.call(this,k,v);if(this===localStorage&&k===key&&once){once=false;original.call(this,k,external)}return r}}""",[KEY,rawexternal])
    try:
        name(p).fill('QA pending race')
        expect(conflict(p)).to_be_visible(timeout=30000)
        notice(p,'Запись выполнена, но данные маршрутов уже изменились')
        assert saved(p)==rawexternal
        expect(name(p)).to_have_value('QA pending race')
    finally:restore_storage(p)
    refresh(p);expect(recovery(p)).to_be_visible();expect(name(p)).to_have_value('QA pending race')
    assert saved(p)==rawexternal
    p.close()

def fail_storage(page):
    page.evaluate("""key=>{const original=Storage.prototype.setItem;window.__qaRestoreStorage=()=>{Storage.prototype.setItem=original;delete window.__qaRestoreStorage};Storage.prototype.setItem=function(k,v){if(this===localStorage&&k===key)throw new DOMException('synthetic quota','QuotaExceededError');return original.call(this,k,v)}}""",KEY)
def restore_storage(page):page.evaluate('()=>window.__qaRestoreStorage?.()')
def scenario_quota(ctx):
    p=fresh_page(ctx)
    initial=saved(p);fail_storage(p)
    name(p).fill('QA one point');addpoint(p,P3)
    expect(status(p)).to_contain_text('Черновик не сохранён.');assert_banner_fit(p)
    expect(status(p)).not_to_contain_text('Черновик сохранён автоматически')
    assert saved(p)==initial
    expect(name(p)).to_have_value('QA one point')
    expect(p.get_by_role('button',name='Экспорт маршрутов',exact=True)).to_be_disabled()
    restore_storage(p);retry(p);waitdraft(p,'QA one point',[P3])
    expect(status(p)).to_contain_text('Черновик сохранён автоматически')
    q=fresh_page(ctx);expect(name(q)).to_have_value('QA one point');q.close()
    addpoint(p,P4);waitdraft(p,'QA one point',[P3,P4]);before=saved(p)
    fail_storage(p);p.get_by_role('button',name='Сохранить маршрут',exact=True).click()
    notice(p,'Не удалось сохранить маршруты в браузере.')
    expect(status(p)).not_to_contain_text('Черновик не сохранён.') # draft itself was durable
    assert saved(p)==before;expect(listbox(p)).not_to_contain_text('QA one point')
    expect(name(p)).to_have_value('QA one point')
    restore_storage(p);p.get_by_role('button',name='Сохранить маршрут',exact=True).click();notice(p,'Маршрут сохранён.')
    raw=saved(p);route=parsed(p)['routes'][0]
    upload(p,'QA imported',[P1,P2]);fail_storage(p);p.get_by_role('button',name='Добавить маршруты',exact=True).click()
    expect(p.locator('.marker-transfer:visible')).to_contain_text('Импорт не сохранён.')
    expect(p.locator('.route-import-preview')).to_be_visible();assert saved(p)==raw
    expect(listbox(p)).not_to_contain_text('QA imported')
    restore_storage(p);p.get_by_role('button',name='Добавить маршруты',exact=True).click()
    expect(p.locator('.marker-transfer:visible')).to_contain_text('Добавлено маршрутов: 1.')
    assert [r['name'] for r in parsed(p)['routes']]==['QA one point','QA imported']
    expect(status(p)).to_have_count(0)
    raw=saved(p);fail_storage(p);p.once('dialog',lambda d:d.accept())
    p.get_by_role('button',name='Удалить маршрут QA one point',exact=True).click();notice(p,'Не удалось сохранить маршруты в браузере.')
    expect(status(p)).to_contain_text('Запись не выполнена.')
    expect(p.get_by_role('button',name='Удалить маршрут QA one point',exact=True)).to_be_enabled()
    assert saved(p)==raw;expect(listbox(p)).to_contain_text('QA one point')
    restore_storage(p);p.once('dialog',lambda d:d.accept())
    p.get_by_role('button',name='Удалить маршрут QA one point',exact=True).click();notice(p,'Маршрут удалён.')
    assert len(parsed(p)['routes'])==1 and parsed(p)['routes'][0]['name']=='QA imported'
    # Repeated import remains a deduplicated preview, no additional write.
    upload(p,'QA imported',[P1,P2])
    expect(p.get_by_role('button',name='Добавить маршруты',exact=True)).to_be_disabled()
    saved_final=saved(p)
    assert export(p)['routes']==[{'name':'QA imported','points':[P1,P2]}]
    q=fresh_page(ctx);assert saved(q)==saved_final;expect(listbox(q)).to_contain_text('QA imported');q.close();p.close()
if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=EXE,args=ARGS,proxy=PROXY)
        try:
            for w,h in ([(320,700)] if os.environ.get('DAYZ_ROUTE_320_ONLY')=='1' else [(320,700),(390,844)]):
                for scenario in (scenario_two_tabs,scenario_edit_delete_import,scenario_autosaved_draft_conflict,scenario_generation,scenario_unreadable_storage,scenario_postwrite_verification,scenario_quota):
                    ctx=new_context(browser,w,h)
                    try:scenario(ctx)
                    finally:ctx.close()
                    print(f'{w}x{h}: {scenario.__name__} passed',flush=True)
        finally:browser.close()
        if os.environ.get('DAYZ_SKIP_ACTIVE_WORKER')!='1':
            with tempfile.TemporaryDirectory(prefix='dayz-route-worker-') as profile:
                ctx=pw.chromium.launch_persistent_context(profile,executable_path=EXE,args=ARGS,proxy=PROXY,ignore_https_errors=bool(PROXY),viewport={'width':390,'height':844},accept_downloads=True)
                try:
                    prime=ctx.pages[0];open_map(prime);prime.evaluate('()=>navigator.serviceWorker.ready')
                    prime.reload(wait_until='domcontentloaded',timeout=90000)
                    prime.wait_for_function('navigator.serviceWorker.controller !== null',timeout=90000)
                    scenario_two_tabs(ctx)
                finally:ctx.close()
                print('390x844 active worker: scenario_two_tabs passed',flush=True)
