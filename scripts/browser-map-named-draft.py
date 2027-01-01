"""Named new marker draft coordinates must be independent of browsing.

Use only fresh synthetic local profiles. DAYZ_EXPECT_BASELINE=1 reproduces #18.
"""
import json
import os
import re
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from importlib.machinery import SourceFileLoader

shared=SourceFileLoader('marker_draft',str(Path(__file__).with_name('browser-map-marker-draft.py'))).load_module()
BASE,EXE,ARGS,PROXY,KEY,LEGACY,POPUP=shared.BASE,shared.EXE,shared.ARGS,shared.PROXY,shared.KEY,shared.LEGACY,shared.POPUP
PUMP,ANCHOR,TRAIN,FUEL=(13391.9,6276.5),(13481.7,6116.1),(13213.5,6894),(13369.9,6611.6)
DRAFT_NAME='QA intended pump'
def seed(ctx):
    state={LEGACY:json.dumps(dict(extent=dict(width=10000,height=10000),markers=[shared.OLD]))}
    ctx.add_init_script('Object.entries('+json.dumps(state)+').forEach(([k,v])=>{if(!localStorage.getItem(k))localStorage.setItem(k,v)})')

def popup_to(page,kind,query,point):
    shared.panel(page,'Поиск')
    page.get_by_role('button',name='Быстрый поиск',exact=True).click()
    page.locator('.search-panel input[type=search]').first.fill(query)
    hit=page.locator(f'[data-search-group="{kind}"] .marker-focus').filter(has_text=f'X {point[0]} · Z {point[1]}')
    expect(hit).to_have_count(1,timeout=30000)
    hit.click()
    popup=page.locator(POPUP).filter(has_text=f'X {point[0]} · Z {point[1]}')
    expect(popup).to_contain_text(f'X {point[0]} · Z {point[1]}',timeout=30000)
    shared.coords(page,point)
    return popup

def start(page,worker=False):
    shared.open_map(page)
    if worker:
        page.wait_for_function("async()=>{const r=await navigator.serviceWorker.ready;return r.active?.state==='activated'}",timeout=60000)
        page.wait_for_timeout(1000)
        page.reload(wait_until='domcontentloaded')
        page.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
        expect(page.locator('.coordinate-value')).to_contain_text('13575',timeout=30000)
    popup=popup_to(page,'water','вода',PUMP)
    popup.get_by_role('button',name='Создать метку здесь',exact=True).click()
    f=shared.fields(page,'Водяная колонка',PUMP)
    f.get_by_label('Название').fill(DRAFT_NAME)
    return f

def browse_train_and_create(page):
    popup=popup_to(page,'event','Train_Accident_Solnichniy',TRAIN)
    popup.get_by_role('button',name='Создать метку здесь',exact=True).click()
    expect(page.locator('.panel-notice')).to_contain_text('Сначала добавьте метку или сбросьте текущий черновик.')

def save(page,name,point):
    f=shared.fields(page,name,point)
    f.get_by_role('button',name='Добавить метку',exact=True).click()
    expect(page.locator('.panel-notice')).to_contain_text('Метка добавлена.')
    m=shared.marks(page)[-1]
    assert (m['label'],m['x'],m['y'])==(name,*point),m

def baseline(page,w,h):
    start(page);before=shared.storage(page)
    browse_train_and_create(page)
    shared.fields(page,DRAFT_NAME,TRAIN)
    assert shared.storage(page)==before
    save(page,DRAFT_NAME,TRAIN)
    print(f'{w}x{h} BASELINE #18: named new pump draft moved silently to train coordinates despite create guard',flush=True)

def candidate(page,w,h,worker=False):
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    start(page,worker);before=shared.storage(page)
    browse_train_and_create(page)
    shared.fields(page,DRAFT_NAME,PUMP)
    assert shared.storage(page)==before
    # Current name and original point persisted without explicit relocate.
    save(page,DRAFT_NAME,PUMP)
    saved=shared.storage(page)
    # Untitled drafts still follow selection; name freezes the exact position.
    shared.go_to(page,ANCHOR);shared.panel(page,'Метки')
    f=shared.fields(page,'',ANCHOR);f.get_by_label('Название').fill('QA explicit move')
    popup=popup_to(page,'event','Train_Accident_Solnichniy',TRAIN)
    shared.close_popup(page);shared.panel(page,'Метки')
    f=shared.fields(page,'QA explicit move',ANCHOR)
    expect(f.get_by_role('button',name=re.compile('Использовать выбранную точку'))).to_contain_text('X 13213.5 · Z 6894')
    assert shared.storage(page)==saved
    f.get_by_role('button',name=re.compile('Использовать выбранную точку')).click()
    shared.fields(page,'QA explicit move',TRAIN)
    # Explicit manual inputs remain editable, including decimals.
    f.get_by_label('X',exact=True).fill('13214.125');f.get_by_label('Z',exact=True).fill('6894.25')
    shared.go_to(page,FUEL);shared.panel(page,'Метки')
    shared.fields(page,'QA explicit move',(13214.125,6894.25))
    assert shared.storage(page)==saved
    save(page,'QA explicit move',(13214.125,6894.25))
    # Legacy-grid coordinates are unknown, not an accidental origin.
    saved=shared.storage(page);legacy=shared.storage(page,LEGACY)
    page.locator('.legacy-markers summary').click()
    page.locator('.legacy-markers .marker-focus').filter(has_text=shared.OLD['label']).click()
    f=shared.form(page)
    expect(f.get_by_label('Название')).to_have_value(shared.OLD['label'])
    expect(f.get_by_label('X',exact=True)).to_have_value('')
    expect(f.get_by_label('Z',exact=True)).to_have_value('')
    f.get_by_role('button',name='Добавить метку',exact=True).click()
    assert shared.storage(page)==saved
    shared.go_to(page,PUMP);shared.panel(page,'Метки')
    expect(f.get_by_label('X',exact=True)).to_have_value('')
    f.get_by_role('button',name=re.compile('Использовать выбранную точку')).click()
    shared.fields(page,shared.OLD['label'],PUMP)
    assert shared.storage(page)==saved and shared.storage(page,LEGACY)==legacy
    save(page,shared.OLD['label'],PUMP)
    saved=shared.storage(page)
    # A reset discards the name and resumes prefill without a write.
    shared.go_to(page,TRAIN);shared.panel(page,'Метки')
    f=shared.fields(page,'',TRAIN);f.get_by_label('Название').fill('QA discard')
    shared.go_to(page,FUEL);shared.panel(page,'Метки')
    shared.fields(page,'QA discard',TRAIN)
    f.get_by_role('button',name='Сбросить черновик',exact=True).click()
    shared.fields(page,'',FUEL)
    assert shared.storage(page)==saved
    with page.expect_download(timeout=30000) as captured:
        page.get_by_role('button',name='Экспорт меток',exact=True).click()
    exported=json.loads(Path(captured.value.path()).read_bytes())
    assert exported['markers']==[
        {'label':DRAFT_NAME,'x':PUMP[0],'z':PUMP[1]},
        {'label':'QA explicit move','x':13214.125,'z':6894.25},
        {'label':shared.OLD['label'],'x':PUMP[0],'z':PUMP[1]}
    ],exported
    assert shared.storage(page,LEGACY)==legacy and not errors,errors
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
    print(f'{w}x{h} worker={worker}: named draft protected, explicit relocate, manual coords, untitled/reset prefill and deliberate legacy recovery, exact export',flush=True)

if __name__=='__main__':
    baseline_mode=os.environ.get('DAYZ_EXPECT_BASELINE')=='1'
    ordinary_only=os.environ.get('DAYZ_MARKER_ORDINARY_ONLY')=='1'
    with sync_playwright() as p:
        for w,h in [(320,700),(390,844)]:
            browser=p.chromium.launch(executable_path=EXE,args=ARGS,proxy=PROXY)
            ctx=browser.new_context(viewport={'width':w,'height':h},service_workers='block',accept_downloads=True,ignore_https_errors=bool(PROXY))
            seed(ctx)
            try:
                if baseline_mode:baseline(ctx.new_page(),w,h)
                else:candidate(ctx.new_page(),w,h)
            finally:browser.close()
            if baseline_mode or ordinary_only:continue
            with tempfile.TemporaryDirectory(prefix='dayz-named-draft-worker-') as profile:
                ctx=p.chromium.launch_persistent_context(profile,executable_path=EXE,args=ARGS,viewport={'width':w,'height':h},accept_downloads=True,ignore_https_errors=bool(PROXY))
                seed(ctx)
                try:candidate(ctx.pages[0],w,h,True)
                finally:ctx.close()
