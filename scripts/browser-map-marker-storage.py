"""Two-window marker integrity with exact synthetic draft/import recovery.

Run against an integrated local build (DAYZ_BASE_URL, DAYZ_CHROMIUM). No
actual user data; shared contexts are fresh and all failure injection targets
only a single test-region key. DAYZ_MARKER_WORKER_ONLY=1 / ORDINARY_ONLY=1
select profile modes.
"""
import json, os, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
ARGS=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']
PROXY={'server':os.environ['HTTPS_PROXY']} if BASE.startswith('https') and 'HTTPS_PROXY' in os.environ else None
URL=BASE+'/map?region=chernarus&mode=cartographic&x=13575&z=6480&zoom=0'
KEY='dayz-native-map-v2:chernarus'
LIKEY='dayz-native-map-v2:livonia'
PUMP=(13391.9,6276.5)
TRAIN=(13213.5,6894)
NEW=(13481.7,6116.1)

def open_map(page, url=URL):
    page.goto(url,wait_until='domcontentloaded',timeout=90000)
    expect(page.locator('.native-map')).to_be_visible(timeout=90000)
    expect(page.locator('.coordinate-value')).to_contain_text('13575' if url==URL else '6400',timeout=90000)
    panel(page)

def panel(page):
    tab=page.locator('#map-panel .panel-tabs').get_by_role('button',name='Метки',exact=True)
    if not tab.is_visible():
        page.get_by_role('button',name='Поиск на карте',exact=True).click()
    tab.click()
    expect(tab).to_have_attribute('aria-pressed','true')
    expect(page.locator('.personal-panel:visible .marker-list')).to_be_visible()

def form(page):
    return page.locator('.personal-panel .marker-form:visible')

def switch_region(page,region):
    close=page.get_by_role('button',name='Закрыть панель карты',exact=True)
    if close.is_visible():close.click()
    selector=page.get_by_role('combobox',name='Регион',exact=True)
    selector.select_option(region);expect(selector).to_have_value(region)
    panel(page)

def browse(page,point):
    tab=page.locator('#map-panel .panel-tabs').get_by_role('button',name='Поиск',exact=True)
    tab.click()
    page.get_by_label('X / Z (м)',exact=True).fill(f'{point[0]} {point[1]}')
    page.get_by_role('button',name='Перейти',exact=True).click()
    expect(page.locator('.coordinate-value')).to_contain_text(f'X {point[0]} · Z {point[1]}')
    panel(page)

def notice(page,text):
    expect(page.locator('.panel-notice')).to_contain_text(text,timeout=30000)

def fields(page,name,point,fill=False):
    f=form(page)
    for label,value in [('Название',name),('X',str(point[0])),('Z',str(point[1]))]:
        control=f.get_by_label(label,exact=True)
        if fill:control.fill(value)
        expect(control).to_have_value(value)
    return f

def stored(page,key=KEY):
    return page.evaluate('key=>localStorage.getItem(key)',key)

def marks(page,key=KEY):
    raw=stored(page,key)
    return json.loads(raw)['markers'] if raw else []

def values(page,key=KEY):
    return [(v['label'],v['x'],v['y']) for v in marks(page,key)]

def add(page,label,point):
    fields(page,label,point,fill=True).get_by_role('button',name='Добавить метку',exact=True).click()
    notice(page,'Метка добавлена.')

def edit(page,old,new,point):
    page.get_by_role('button',name='Изменить '+old,exact=True).click()
    fields(page,new,point,fill=True)

def save_edit(page):
    form(page).get_by_role('button',name='Сохранить метку',exact=True).click()
    notice(page,'Метка обновлена.')

def assert_width(page):
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')

def conflict(page):
    expect(page.get_by_test_id('marker-storage-status')).to_contain_text('другой вкладке',timeout=30000)
    assert_width(page)

def refresh(page):
    page.get_by_role('button',name='Обновить сохранённые метки',exact=True).click()
    expect(page.get_by_test_id('marker-storage-status')).to_have_count(0)
    notice(page,'Список сохранённых меток обновлён.')

def upload(page,name,point):
    raw=json.dumps(dict(format='dayz-helper-markers',version=1,region='chernarus',markers=[dict(label=name,x=point[0],z=point[1])])).encode()
    page.get_by_label('Импорт личных меток JSON').set_input_files({'name':'QA-markers.json','mimeType':'application/json','buffer':raw})

def export_matches(page,key=KEY):
    with page.expect_download(timeout=30000) as captured:
        page.get_by_role('button',name='Экспорт меток',exact=True).click()
    exported=json.loads(Path(captured.value.path()).read_bytes())
    assert exported==dict(format='dayz-helper-markers',version=1,region='chernarus',markers=[dict(label=m['label'],x=m['x'],z=m['y']) for m in marks(page,key)]),exported

def marker_list(page):
    return page.locator('.personal-panel:visible .marker-list')

def cross_tab(ctx,w,h,worker=False):
    a=ctx.new_page();b=ctx.new_page()
    open_map(a);open_map(b)
    if worker:
        for page in [a,b]:
            page.wait_for_function('!!navigator.serviceWorker.controller',timeout=60000)
    # Independent additions. Both tabs were initialized before first write.
    fields(b,'QA B',TRAIN,fill=True)
    add(a,'QA A',PUMP)
    raw_a=stored(a);conflict(b)
    expect(form(b).get_by_role('button',name='Добавить метку',exact=True)).to_be_disabled()
    fields(b,'QA B',TRAIN)
    assert stored(b)==raw_a
    refresh(b);fields(b,'QA B',TRAIN)
    form(b).get_by_role('button',name='Добавить метку',exact=True).click();notice(b,'Метка добавлена.')
    assert values(b)==[('QA A',*PUMP),('QA B',*TRAIN)]
    c=ctx.new_page()
    c.add_init_script("window.addEventListener('storage',e=>{if(window.__qaMuteStorage&&e.key==='dayz-native-map-v2:chernarus')e.stopImmediatePropagation()},true)")
    open_map(c)
    expect(marker_list(c)).to_contain_text('QA A');expect(marker_list(c)).to_contain_text('QA B')
    export_matches(c)
    # Stale edit of an ID changed in another tab cannot overwrite it.
    conflict(a);refresh(a);edit(a,'QA A','QA A draft',NEW)
    original=marks(a)[0]['id']
    edit(b,'QA A','QA A remote',PUMP);save_edit(b)
    raw_latest=stored(b);conflict(a)
    fields(a,'QA A draft',NEW)
    refresh(a)
    fields(a,'QA A draft',NEW)
    expect(a.get_by_test_id('marker-edit-conflict')).to_be_visible()
    assert_width(a)
    expect(form(a).get_by_role('button',name='Сохранить метку',exact=True)).to_be_disabled()
    assert stored(a)==raw_latest and marks(a)[0]['id']==original
    form(a).get_by_role('button',name='Добавить черновик как новую метку',exact=True).click()
    fields(a,'QA A draft',NEW)
    form(a).get_by_role('button',name='Добавить метку',exact=True).click();notice(a,'Метка добавлена.')
    assert values(a)==[('QA A remote',*PUMP),('QA B',*TRAIN),('QA A draft',*NEW)]
    assert marks(a)[0]['id']==original and marks(a)[2]['id']!=original
    # Delete from B: C never resurrects an externally deleted record. A stale
    # event may be absent, so suppress storage events on C before another edit.
    conflict(b);refresh(b);conflict(c);refresh(c)
    edit(c,'QA B','QA B unsaved edit',NEW)
    b.get_by_role('button',name='Удалить QA B',exact=True).click();notice(b,'Метка удалена.')
    raw_deleted=stored(b);conflict(c);refresh(c)
    fields(c,'QA B unsaved edit',NEW)
    expect(c.get_by_test_id('marker-edit-conflict')).to_be_visible()
    expect(form(c).get_by_role('button',name='Сохранить метку',exact=True)).to_be_disabled()
    form(c).get_by_role('button',name='Отменить редактирование',exact=True).click()
    expect(marker_list(c)).not_to_contain_text('QA B')
    assert stored(c)==raw_deleted
    c.evaluate('()=>window.__qaMuteStorage=true')
    edit(b,'QA A remote','QA A remote 2',PUMP);save_edit(b)
    before=stored(b)
    # Stale delete without an event still hits the exact snapshot check.
    c.get_by_role('button',name='Удалить QA A remote',exact=True).click()
    conflict(c);assert stored(c)==before
    expect(marker_list(c)).to_contain_text('QA A remote')
    # Import pending whilst stale, then exactly once after explicit refresh.
    upload(c,'QA import',TRAIN)
    expect(c.get_by_test_id('marker-import-pending')).to_be_visible()
    assert_width(c)
    expect(c.get_by_role('button',name='Повторить импорт меток',exact=True)).to_be_disabled()
    assert stored(c)==before
    refresh(c);expect(c.get_by_test_id('marker-import-pending')).to_be_visible()
    c.get_by_role('button',name='Повторить импорт меток',exact=True).click();notice(c,'Добавлено меток: 1. Дубликаты пропущены: 0.')
    expect(c.get_by_test_id('marker-import-pending')).to_have_count(0)
    assert values(c)==[('QA A remote 2',*PUMP),('QA A draft',*NEW),('QA import',*TRAIN)]
    raw=stored(c)
    upload(c,'QA import',TRAIN);notice(c,'Добавлено меток: 0. Дубликаты пропущены: 1.')
    assert stored(c)==raw
    export_matches(c)
    # A separate regional key never blocks the CH writer.
    d=ctx.new_page();open_map(d,BASE+'/map?region=livonia&mode=schematic&x=6400&z=6400&zoom=0')
    add(d,'QA Livonia',(6400.25,6401.75))
    assert values(d,LIKEY)==[('QA Livonia',6400.25,6401.75)]
    expect(c.get_by_test_id('marker-storage-status')).to_have_count(0)
    assert stored(c)==raw
    add(c,'QA CH after LI',(5000.25,5001.75))
    assert values(c)[-1]==('QA CH after LI',5000.25,5001.75)
    # Fresh reader and exported backup agree exactly.
    fresh=ctx.new_page();open_map(fresh);assert values(fresh)==values(c)
    expect(marker_list(fresh)).to_contain_text('QA CH after LI')
    export_matches(fresh)
    for page in [a,b,c,d,fresh]:page.close()
    print(f'{w}x{h} worker={worker}: multi-tab add/edit/delete/import conflict, recovery, no stale-event dependency, other region and fresh backup pass',flush=True)

def inject_failure(page):
    page.evaluate("""key=>{const original=Storage.prototype.setItem; window.__qaMarkerRestore=()=>{Storage.prototype.setItem=original;delete window.__qaMarkerRestore}; Storage.prototype.setItem=function(k,v){if(this===localStorage&&k===key)throw new DOMException('synthetic quota','QuotaExceededError');return original.call(this,k,v)}}""",KEY)

def restore(page):
    page.evaluate('()=>window.__qaMarkerRestore?.()')

def failure(page):
    expect(page.get_by_test_id('marker-storage-status')).to_contain_text('Не удалось записать метки',timeout=30000)
    notice(page,'Не удалось сохранить данные в браузере.')
    assert_width(page)

def quota(ctx,w,h):
    page=ctx.new_page();open_map(page)
    add(page,'QA saved',PUMP);old=stored(page);oldid=marks(page)[0]['id']
    # Failed new marker or failed edit remains a draft, not a durable record.
    fields(page,'QA pending',TRAIN,fill=True);inject_failure(page)
    try:
        form(page).get_by_role('button',name='Добавить метку',exact=True).click();failure(page)
        fields(page,'QA pending',TRAIN);assert stored(page)==old
        expect(marker_list(page)).not_to_contain_text('QA pending')
        # Failed named new draft must survive browsing and region return.
        browse(page,NEW);fields(page,'QA pending',TRAIN)
        switch_region(page,'livonia');expect(form(page).get_by_label('Название',exact=True)).to_have_value('')
        assert stored(page,LIKEY) is None
        switch_region(page,'chernarus');fields(page,'QA pending',TRAIN)
        assert stored(page)==old
        browse(page,NEW);fields(page,'QA pending',TRAIN)
        # Explicit relocation deliberately moves the pending draft, no write.
        form(page).get_by_role('button',name='Использовать выбранную точку:',exact=False).click()
        fields(page,'QA pending',NEW);assert stored(page)==old
        fields(page,'QA pending',TRAIN,fill=True)
    finally:restore(page)
    form(page).get_by_role('button',name='Добавить метку',exact=True).click();notice(page,'Метка добавлена.')
    assert values(page)==[('QA saved',*PUMP),('QA pending',*TRAIN)]
    old=stored(page)
    edit(page,'QA saved','QA renamed',NEW);inject_failure(page)
    try:
        form(page).get_by_role('button',name='Сохранить метку',exact=True).click();failure(page)
        fields(page,'QA renamed',NEW);assert stored(page)==old
        expect(marker_list(page)).to_contain_text('QA saved')
        expect(marker_list(page)).not_to_contain_text('QA renamed')
    finally:restore(page)
    save_edit(page);assert marks(page)[0]==dict(id=oldid,label='QA renamed',x=NEW[0],y=NEW[1])
    old=stored(page);inject_failure(page)
    try:
        page.get_by_role('button',name='Удалить QA pending',exact=True).click();failure(page)
        expect(marker_list(page)).to_contain_text('QA pending')
        assert stored(page)==old
    finally:restore(page)
    page.get_by_role('button',name='Удалить QA pending',exact=True).click();notice(page,'Метка удалена.')
    old=stored(page);inject_failure(page)
    try:
        upload(page,'QA imported',TRAIN);failure(page)
        expect(page.get_by_test_id('marker-import-pending')).to_be_visible()
        expect(marker_list(page)).not_to_contain_text('QA imported')
        assert stored(page)==old
        export_matches(page)
        switch_region(page,'livonia')
        expect(page.get_by_test_id('marker-import-pending')).to_have_count(0)
        switch_region(page,'chernarus')
        expect(page.get_by_test_id('marker-import-pending')).to_be_visible()
        assert stored(page)==old
    finally:restore(page)
    page.get_by_role('button',name='Повторить импорт меток',exact=True).click()
    notice(page,'Добавлено меток: 1. Дубликаты пропущены: 0.')
    expect(page.get_by_test_id('marker-import-pending')).to_have_count(0)
    assert values(page)==[('QA renamed',*NEW),('QA imported',*TRAIN)]
    fresh=ctx.new_page();open_map(fresh);assert values(page)==values(fresh);export_matches(fresh)
    page.close();fresh.close()
    print(f'{w}x{h}: quota rejection of add/edit/delete/import retained draft and exact bytes/list; retries and fresh backup pass',flush=True)

def queued_region_switch(ctx,w,h):
    page=ctx.new_page();open_map(page)
    assert page.evaluate('()=>!!navigator.locks')
    page.evaluate("""key=>{window.__qaHeld=false;navigator.locks.request(key,()=>new Promise(resolve=>{window.__qaRelease=resolve;window.__qaHeld=true}))}""",KEY)
    page.wait_for_function('window.__qaHeld===true',timeout=30000)
    try:
        fields(page,'QA waiting',TRAIN,fill=True).get_by_role('button',name='Добавить метку',exact=True).click()
        expect(form(page).get_by_role('button',name='Добавить метку',exact=True)).to_be_disabled()
        assert stored(page) is None
        switch_region(page,'livonia');expect(form(page).get_by_label('Название',exact=True)).to_have_value('')
        switch_region(page,'chernarus');fields(page,'QA waiting',TRAIN)
        assert stored(page) is None and stored(page,LIKEY) is None
    finally:page.evaluate('()=>window.__qaRelease?.()')
    # Wait for the queued callback to run after A→B→A; it must cancel.
    page.evaluate('key=>navigator.locks.request(key,()=>{})',KEY)
    assert stored(page) is None and stored(page,LIKEY) is None
    fields(page,'QA waiting',TRAIN).get_by_role('button',name='Добавить метку',exact=True).click();notice(page,'Метка добавлена.')
    assert values(page)==[('QA waiting',*TRAIN)]
    page.close()
    print(f'{w}x{h}: queued write cancelled across region return, exact draft recovery and explicit retry pass',flush=True)

def committed_then_stale(ctx,w,h):
    page=ctx.new_page();open_map(page)
    add(page,'QA saved',PUMP)
    old=json.loads(stored(page))
    other={**old,'markers':[*old['markers'],{'id':'qa-other-writer','label':'QA newer copy','x':NEW[0],'y':NEW[1]}]}
    other_raw=json.dumps(other)
    # Represent a subsequent (e.g. uncooperative older client) write after the
    # successful setItem, before the app can consume the result. No storage
    # event in this tab, so only the explicit post-write read can detect it.
    page.evaluate("""({key,raw})=>{const original=Storage.prototype.setItem;let armed=true;window.__qaMarkerRestore=()=>{Storage.prototype.setItem=original;delete window.__qaMarkerRestore};Storage.prototype.setItem=function(k,v){const result=original.call(this,k,v);if(armed&&this===localStorage&&k===key){armed=false;original.call(this,k,raw)}return result}}""",{'key':KEY,'raw':other_raw})
    try:
        fields(page,'QA attempted',TRAIN,fill=True).get_by_role('button',name='Добавить метку',exact=True).click()
        conflict(page)
        notice(page,'Запись выполнена, но сохранённые метки уже изменились')
        expect(form(page).get_by_label('Название',exact=True)).to_have_value('')
        assert stored(page)==other_raw
    finally:restore(page)
    refresh(page)
    expect(marker_list(page)).to_contain_text('QA newer copy')
    expect(marker_list(page)).not_to_contain_text('QA attempted')
    export_matches(page)
    # A succeeded write whose verification read fails is not an unsaved draft
    # or a promise of current state: block next mutation until explicit reload.
    page.evaluate("""key=>{const set=Storage.prototype.setItem,get=Storage.prototype.getItem;let wrote=false;window.__qaMarkerRestore=()=>{Storage.prototype.setItem=set;Storage.prototype.getItem=get;delete window.__qaMarkerRestore};Storage.prototype.setItem=function(k,v){const result=set.call(this,k,v);if(this===localStorage&&k===key)wrote=true;return result};Storage.prototype.getItem=function(k){if(wrote&&this===localStorage&&k===key)throw new DOMException('synthetic read','SecurityError');return get.call(this,k)}}""",KEY)
    try:
        fields(page,'QA saved but unchecked',TRAIN,fill=True).get_by_role('button',name='Добавить метку',exact=True).click()
        expect(page.get_by_test_id('marker-storage-status')).to_contain_text('Не удалось проверить актуальность')
        notice(page,'Запись выполнена, но не удалось проверить актуальность списка.')
        assert_width(page)
        expect(form(page).get_by_label('Название',exact=True)).to_have_value('')
        expect(form(page).get_by_role('button',name='Добавить метку',exact=True)).to_be_disabled()
    finally:restore(page)
    assert values(page)==[('QA saved',*PUMP),('QA newer copy',*NEW),('QA saved but unchecked',*TRAIN)]
    refresh(page);export_matches(page)
    page.close()
    print(f'{w}x{h}: post-write replacement/read failure explicitly block stale status with no duplicate draft',flush=True)

def unreadable_workspace(ctx,w,h):
    broken='{not valid json' if w==320 else '{"extent":{"width":15360,"height":15360}}'
    ctx.add_init_script("if(localStorage.getItem("+json.dumps(KEY)+")===null)localStorage.setItem("+json.dumps(KEY)+","+json.dumps(broken)+")")
    page=ctx.new_page();open_map(page)
    expect(page.get_by_test_id('marker-storage-status')).to_contain_text('Не удалось прочитать сохранённые метки')
    assert_width(page)
    f=fields(page,'QA unreadable draft',TRAIN,fill=True)
    expect(f.get_by_role('button',name='Добавить метку',exact=True)).to_be_disabled()
    upload(page,'QA unreadable import',NEW)
    expect(page.get_by_test_id('marker-import-pending')).to_be_visible()
    expect(page.get_by_role('button',name='Повторить импорт меток',exact=True)).to_be_disabled()
    assert stored(page)==broken
    page.get_by_role('button',name='Обновить сохранённые метки',exact=True).click()
    expect(page.get_by_test_id('marker-storage-status')).to_contain_text('Не удалось прочитать сохранённые метки')
    assert stored(page)==broken
    # Repair by an explicit external data restoration, not by normal UI save.
    valid=json.dumps({'extent':{'width':15360,'height':15360},'markers':[{'id':'qa-recovered-old','label':'QA recovered old','x':PUMP[0],'y':PUMP[1]}]})
    page.evaluate('({key,raw})=>localStorage.setItem(key,raw)',{'key':KEY,'raw':valid})
    refresh(page);fields(page,'QA unreadable draft',TRAIN)
    expect(page.get_by_test_id('marker-import-pending')).to_be_visible()
    expect(marker_list(page)).to_contain_text('QA recovered old')
    assert stored(page)==valid
    f.get_by_role('button',name='Добавить метку',exact=True).click();notice(page,'Метка добавлена.')
    page.get_by_role('button',name='Повторить импорт меток',exact=True).click()
    notice(page,'Добавлено меток: 1. Дубликаты пропущены: 0.')
    assert values(page)==[('QA recovered old',*PUMP),('QA unreadable draft',*TRAIN),('QA unreadable import',*NEW)]
    old=stored(page)
    # A formerly readable workspace becoming malformed cannot be replaced
    # by edited markers. The old visible list and exact draft are retained.
    edit(page,'QA recovered old','QA re-edited',TRAIN)
    page.evaluate('key=>localStorage.setItem(key,"[]")',KEY)
    form(page).get_by_role('button',name='Сохранить метку',exact=True).click();conflict(page)
    page.get_by_role('button',name='Обновить сохранённые метки',exact=True).click()
    expect(page.get_by_test_id('marker-storage-status')).to_contain_text('Не удалось прочитать сохранённые метки')
    expect(marker_list(page)).to_contain_text('QA recovered old')
    fields(page,'QA re-edited',TRAIN)
    assert stored(page)=='[]'
    page.evaluate('({key,raw})=>localStorage.setItem(key,raw)',{'key':KEY,'raw':old})
    refresh(page);fields(page,'QA re-edited',TRAIN);save_edit(page)
    assert marks(page)[0]==dict(id='qa-recovered-old',label='QA re-edited',x=TRAIN[0],y=TRAIN[1])
    export_matches(page)
    page.close()
    print(f'{w}x{h}: malformed initial/refresh snapshots never overwritten, pending draft/import recovery and explicit repair pass',flush=True)

if __name__=='__main__':
    worker_only=os.environ.get('DAYZ_MARKER_WORKER_ONLY')=='1'
    ordinary_only=os.environ.get('DAYZ_MARKER_ORDINARY_ONLY')=='1'
    with sync_playwright() as p:
        for w,h in [(320,700),(390,844)]:
            if not worker_only:
                browser=p.chromium.launch(executable_path=EXE,args=ARGS,proxy=PROXY)
                try:
                    for case in [cross_tab,quota,queued_region_switch,committed_then_stale,unreadable_workspace]:
                        ctx=browser.new_context(viewport={'width':w,'height':h},service_workers='block',accept_downloads=True,ignore_https_errors=bool(PROXY))
                        try:case(ctx,w,h)
                        finally:ctx.close()
                finally:browser.close()
            if ordinary_only:continue
            with tempfile.TemporaryDirectory(prefix='dayz-marker-storage-') as profile:
                ctx=p.chromium.launch_persistent_context(profile,executable_path=EXE,args=ARGS,viewport={'width':w,'height':h},proxy=PROXY,ignore_https_errors=bool(PROXY),accept_downloads=True)
                try:
                    prime=ctx.pages[0];open_map(prime)
                    prime.wait_for_function("async()=>{const r=await navigator.serviceWorker.ready;return r.active?.state==='activated'}",timeout=60000)
                    prime.reload(wait_until='domcontentloaded')
                    prime.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
                    cross_tab(ctx,w,h,True)
                finally:ctx.close()
