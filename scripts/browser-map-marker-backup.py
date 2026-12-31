"""Exact personal marker coordinates and v1 backup round trips.
Run against the integrated production build. DAYZ_EXPECT_BASELINE=1 checks
the old decimal/byte guards instead of expecting successful new behavior.
All markers and files are synthetic; use fresh local-only profiles.
"""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
ARGS=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']
PROXY={'server':os.environ['HTTPS_PROXY']} if BASE.startswith('https') and 'HTTPS_PROXY' in os.environ else None
URL=BASE+'/map?region=chernarus&mode=cartographic&x=13575&z=6480&zoom=0'
KEY='dayz-native-map-v2:chernarus'
LIMIT=1024*1024
X,Z=13481.7,6116.1
NAME='QA точная метка'
RENAMED='QA переименовано'

def new_context(browser,w,h):
    return browser.new_context(viewport={'width':w,'height':h},
        service_workers='block',accept_downloads=True,ignore_https_errors=bool(PROXY))

def open_map(page):
    page.goto(URL,wait_until='domcontentloaded',timeout=90000)
    expect(page.locator('.coordinate-value')).to_contain_text('13575',timeout=90000)
    expect(page.locator('.map-scale')).to_have_text('1 м/px')

def panel(page,name):
    tab=page.locator('#map-panel .panel-tabs').get_by_role('button',name=name,exact=True)
    if not tab.is_visible():
        page.get_by_role('button',name='Поиск на карте',exact=True).click()
    tab.click()
    expect(tab).to_have_attribute('aria-pressed','true')

def mark_form(page):
    return page.locator('.personal-panel .marker-form:visible')

def storage(page):
    return page.evaluate('key=>localStorage.getItem(key)',KEY)

def points(page):
    state=storage(page)
    return json.loads(state)['markers'] if state else []

def assert_one(page,label=NAME):
    actual=points(page)
    assert len(actual)==1 and (actual[0]['label'],actual[0]['x'],actual[0]['y'])==(label,X,Z),actual

def notice(page,text):
    expect(page.locator('.panel-notice')).to_contain_text(text,timeout=30000)

def select_exact(page):
    panel(page,'Поиск')
    page.get_by_label('X / Z (м)',exact=True).fill(f'{X} {Z}')
    page.get_by_role('button',name='Перейти',exact=True).click()
    expect(page.locator('.coordinate-value')).to_contain_text(f'X {X} · Z {Z}')
    panel(page,'Метки')
    form=mark_form(page)
    expect(form.get_by_label('X',exact=True)).to_have_value(str(X))
    expect(form.get_by_label('Z',exact=True)).to_have_value(str(Z))
    return form

def download(page):
    with page.expect_download(timeout=30000) as captured:
        page.get_by_role('button',name='Экспорт меток',exact=True).click()
    f=captured.value
    assert f.suggested_filename=='dayz-helper-chernarus-markers.json'
    return Path(f.path()).read_bytes()

def backup(marks,region='chernarus',version=1):
    return json.dumps(dict(format='dayz-helper-markers',version=version,region=region,markers=marks),ensure_ascii=False,separators=(',',':')).encode('utf-8')

def upload(page,data):
    page.get_by_label('Импорт личных меток JSON').set_input_files({
        'name':'synthetic-markers.json','mimeType':'application/json','buffer':data})

def expect_no_mutation(page,raw,needle):
    before=storage(page);upload(page,raw);notice(page,needle)
    assert storage(page)==before

def check_exact(browser,w,h,baseline=False):
    ctx=new_context(browser,w,h);page=ctx.new_page();errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    try:
        open_map(page);form=select_exact(page);name=form.get_by_label('Название')
        name.fill(NAME);x=form.get_by_label('X',exact=True);z=form.get_by_label('Z',exact=True)
        if baseline:
            assert x.evaluate('e=>e.validity.stepMismatch') and z.evaluate('e=>e.validity.stepMismatch')
            form.get_by_role('button',name='Добавить метку',exact=True).click()
            assert not points(page)
            print(f'{w}x{h} BASELINE: exact fractional coordinates blocked by native step validation',flush=True)
            return
        assert x.evaluate('e=>e.validity.valid') and z.evaluate('e=>e.validity.valid')
        # Native required and in-bounds validation must still prevent writes.
        before=storage(page)
        x.fill('-0.01');assert x.evaluate('e=>e.validity.rangeUnderflow')
        form.get_by_role('button',name='Добавить метку',exact=True).click();assert storage(page)==before
        x.fill('15360.01');assert x.evaluate('e=>e.validity.rangeOverflow')
        form.get_by_role('button',name='Добавить метку',exact=True).click();assert storage(page)==before
        x.fill('');assert x.evaluate('e=>e.validity.valueMissing')
        form.get_by_role('button',name='Добавить метку',exact=True).click();assert storage(page)==before
        x.fill(str(X));name.fill('')
        assert name.evaluate('e=>e.validity.valueMissing')
        form.get_by_role('button',name='Добавить метку',exact=True).click();assert storage(page)==before
        name.fill(NAME);form.get_by_role('button',name='Добавить метку',exact=True).click()
        notice(page,'Метка добавлена.');assert_one(page)
        first_id=points(page)[0]['id']
        open_map(page);panel(page,'Метки')
        expect(page.locator('.marker-list .marker-focus').filter(has_text=NAME)).to_contain_text(f'X {X} · Z {Z}')
        assert_one(page)
        assert points(page)[0]['id']==first_id
        page.get_by_role('button',name='Изменить '+NAME,exact=True).click()
        form=mark_form(page)
        expect(form.get_by_label('X',exact=True)).to_have_value(str(X))
        expect(form.get_by_label('Z',exact=True)).to_have_value(str(Z))
        form.get_by_label('Название').fill(RENAMED)
        form.get_by_role('button',name='Сохранить метку',exact=True).click()
        notice(page,'Метка обновлена.');assert_one(page,RENAMED)
        assert points(page)[0]['id']==first_id
        raw=download(page);data=json.loads(raw)
        assert data==dict(format='dayz-helper-markers',version=1,region='chernarus',markers=[dict(label=RENAMED,x=X,z=Z)])
        assert not errors,errors
    finally:ctx.close()
    ctx=new_context(browser,w,h);page=ctx.new_page();errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    try:
        open_map(page);panel(page,'Метки');upload(page,raw)
        notice(page,'Добавлено меток: 1. Дубликаты пропущены: 0.');assert_one(page,RENAMED)
        # Importing same exact point remains additive and deduplicated.
        expect_no_mutation(page,raw,'Добавлено меток: 0. Дубликаты пропущены: 1.')
        expect_no_mutation(page,backup([dict(label='QA wrong',x=1,z=2)],region='livonia'),'другого региона')
        expect_no_mutation(page,backup([dict(label='QA valid',x=1,z=2),dict(label='QA invalid',x=-1,z=2)]),'неверным названием или координатами')
        expect_no_mutation(page,b'not JSON','корректным JSON')
        expect_no_mutation(page,b' '* (LIMIT+1),'1 МБ')
        # Existing v1 small file still imported and original point retained.
        old=b'{"format":"dayz-helper-markers","version":1,"region":"chernarus","markers":[{"label":"QA old","x":1,"z":2}]}'
        upload(page,old);notice(page,'Добавлено меток: 1. Дубликаты пропущены: 0.')
        assert [(m['label'],m['x'],m['y']) for m in points(page)]==[(RENAMED,X,Z),('QA old',1,2)]
        assert not errors,errors
        print(f'{w}x{h}: exact form, native validation, save/reload/rename, JSON export/import, dedupe and atomic invalid/oversize validation',flush=True)
    finally:ctx.close()

def large(browser,baseline=False):
    w,h=390,844
    marks=[dict(label='地点'*38+f'{i:04d}',x=13500+i%100,z=6400+i//100) for i in range(1000)]
    raw=backup(marks)
    assert 256*1024<len(raw)<LIMIT,(len(raw),LIMIT)
    ctx=new_context(browser,w,h);page=ctx.new_page();errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    try:
        open_map(page);panel(page,'Метки');upload(page,raw)
        if baseline:
            notice(page,'256 КБ');assert not points(page)
            print(f'BASELINE: valid compact Unicode fixture rejected ({len(raw)} bytes)',flush=True)
            return
        notice(page,'Добавлено меток: 1000. Дубликаты пропущены: 0.')
        assert [(m['label'],m['x'],m['y']) for m in points(page)]==[(m['label'],m['x'],m['z']) for m in marks]
        expect_no_mutation(page,backup([dict(label='QA extra',x=1,z=2)]),'предел в 1000 меток')
        raw=download(page)
        assert len(raw)==298097 and json.loads(raw)['markers']==marks,len(raw)
        assert not errors,errors
    finally:ctx.close()
    ctx=new_context(browser,w,h);page=ctx.new_page()
    try:
        open_map(page);panel(page,'Метки');upload(page,raw)
        notice(page,'Добавлено меток: 1000. Дубликаты пропущены: 0.')
        assert [(m['label'],m['x'],m['y']) for m in points(page)]==[(m['label'],m['x'],m['z']) for m in marks]
        expect_no_mutation(page,raw,'Добавлено меток: 0. Дубликаты пропущены: 1000.')
        print(f'{w}x{h}: exported {len(raw)} bytes, 1000 Unicode markers import into fresh profile, identical content and dedupe',flush=True)
    finally:ctx.close()

if __name__=='__main__':
    baseline=os.environ.get('DAYZ_EXPECT_BASELINE')=='1'
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=EXE,args=ARGS,proxy=PROXY)
        try:
            for w,h in [(320,700),(390,844)]:check_exact(browser,w,h,baseline)
            large(browser,baseline)
        finally:browser.close()
