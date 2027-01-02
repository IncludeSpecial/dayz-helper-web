"""Explicit selected-coordinate handoff to the add form, never automatic append.

Use only fresh synthetic profiles against the integrated production build.
DAYZ_EXPECT_BASELINE=1 reproduces the deployed #22 limitation; no modifications.
"""
import json
import os
import runpy
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

h=runpy.run_path(str(Path(__file__).with_name('browser-map-coordinate-zoom.py')))
BASE,EXE,ARGS,PROXY=h['BASE'],h['EXE'],h['ARGS'],h['PROXY']
panel,coords,camera,saved,ready,seed=h['panel'],h['coords'],h['camera'],h['saved'],h['ready'],h['seed']
ROUTES=h['ROUTES']; PUMP=(13391.9,6276.5); MANUAL=(13420.125,6358.75)
BUTTON='Взять координаты выбранной точки'

def route_form(page):
    panel(page,'Маршруты')
    return page.locator('.personal-panel .marker-form:visible')

def select_button(form):
    return form.get_by_role('button',name=BUTTON,exact=False)

def form_values(form,point):
    expect(form.get_by_label('X',exact=True)).to_have_value(str(point[0]))
    expect(form.get_by_label('Z',exact=True)).to_have_value(str(point[1]))

def set_form(form,point):
    form.get_by_label('X',exact=True).fill(str(point[0]))
    form.get_by_label('Z',exact=True).fill(str(point[1]))

def quick_pump(page):
    panel(page,'Поиск')
    page.get_by_role('button',name='Быстрый поиск',exact=True).click()
    page.locator('.search-panel input[type=search]').first.fill('вода')
    hit=page.locator('[data-search-group="water"] .marker-focus').filter(has_text='X 13391.9 · Z 6276.5')
    expect(hit).to_have_count(1,timeout=30000)
    hit.click()
    coords(page,PUMP)

def paste_pump(page):
    panel(page,'Поиск')
    field=page.get_by_label('X / Z (м)',exact=True)
    field.fill('')
    content='1. X 13391.9 · Z 6276.5 — Начало'
    page.evaluate('(text)=>navigator.clipboard.writeText(text)',content)
    field.click()
    field.press('Control+V')
    expect(field).to_have_value(content)
    page.get_by_role('button',name='Перейти',exact=True).click()
    coords(page,PUMP)

def wait_draft(page,points):
    page.wait_for_function("""([key,pts])=>JSON.stringify(JSON.parse(localStorage.getItem(key)).draft.points)===JSON.stringify(pts)""",arg=[ROUTES,points],timeout=30000)
    expect(page.locator('.route-edit-list li')).to_have_count(len(points))
    expect(page.locator('.route-edit-list li').last).to_contain_text('X 13391.9 · Z 6276.5')

def run(page,baseline=False,worker=False):
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    ready(page,'cartographic',1)
    if worker:
        page.wait_for_function("async()=>{const r=await navigator.serviceWorker.ready;return r.active?.state==='activated'}",timeout=60000)
        page.wait_for_timeout(1000)
        page.reload(wait_until='domcontentloaded',timeout=90000)
        page.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
        coords(page,h['START'])
    form=route_form(page)
    expect(page.locator('.coordinate-value')).to_contain_text('Точка')
    if not baseline:expect(select_button(form)).to_contain_text('X 13418 · Z 6357')
    close=page.get_by_role('button',name='Закрыть панель карты',exact=True)
    if close.is_visible():close.click()
    page.get_by_role('button',name='Вся область',exact=True).click()
    expect(page.locator('.coordinate-value')).to_contain_text('Центр')
    form=route_form(page)
    expect(select_button(form)).to_have_count(0)
    # Restore vicinity for distance-ranked quick search (fitMap showed the
    # whole world and the nearest 35 pumps therefore exclude Solnichniy).
    panel(page,'Поиск')
    page.get_by_label('X / Z (м)',exact=True).fill('13418 6357')
    page.get_by_role('button',name='Перейти',exact=True).click()
    coords(page,h['START'])
    # Maintain a distinct, unsaved protected edit unrelated to the route.
    h['edit_marker'](page)
    mark=page.locator('.personal-panel .marker-form:visible')
    mark.get_by_label('X',exact=True).fill('13419.25')
    mark.get_by_label('Z',exact=True).fill('6358.75')
    form=route_form(page)
    set_form(form,MANUAL)
    before=saved(page); original=json.loads(before[ROUTES]); expected=list(original['draft']['points'])
    url=page.url
    page.evaluate("""() => {
      window.__routeSelectionWrites=[];
      for (const name of ['setItem','removeItem','clear']) {
        const original=Storage.prototype[name];
        Object.defineProperty(Storage.prototype,name,{configurable:true,value:function(...args){
          if(this===localStorage) window.__routeSelectionWrites.push([name,args[0]]);
          return original.apply(this,args)
        }});
      }
    }""")
    for choose in (quick_pump,paste_pump):
        choose(page)
        form=route_form(page)
        form_values(form,MANUAL)
        assert saved(page)==before
        if baseline:
            expect(select_button(form)).to_have_count(0)
            continue
        cam=camera(page,layers=True)
        if choose is quick_pump:
            close=page.get_by_role('button',name='Закрыть панель карты',exact=True)
            if close.is_visible():close.click()
            m=page.locator('.native-map')
            m.focus()
            m.press('ArrowRight')
            page.wait_for_timeout(600)
            coords(page,PUMP)
            panned=camera(page,layers=True)
            assert abs(float(panned['x'])-float(cam['x']))>1,(panned,cam)
            cam=panned
        form=route_form(page)
        select=select_button(form)
        expect(select).to_contain_text('X 13391.9 · Z 6276.5')
        expect(select).to_be_enabled()
        tool=page.get_by_role('button',name='Добавлять на карте',exact=True).get_attribute('aria-pressed')
        page.evaluate('window.__routeSelectionWrites=[]')
        select.click()
        form_values(form,PUMP)
        expect(select).to_be_disabled()
        assert select.evaluate('el=>el.scrollWidth <= el.clientWidth+1 && el.getBoundingClientRect().right <= innerWidth+1')
        expect(page.locator('.route-edit-list li')).to_have_count(len(expected))
        assert saved(page)==before and page.evaluate('window.__routeSelectionWrites')==[]
        assert camera(page,layers=True)==cam and page.url==url
        form=route_form(page)
        assert page.get_by_role('button',name='Добавлять на карте',exact=True).get_attribute('aria-pressed')==tool
        form.get_by_role('button',name='Добавить точку',exact=True).click()
        expected.append({'x':PUMP[0],'z':PUMP[1]})
        wait_draft(page,expected)
        after=saved(page)
        assert {k:v for k,v in after.items() if k!=ROUTES}=={k:v for k,v in before.items() if k!=ROUTES}
        assert json.loads(after[ROUTES])['routes']==original['routes']
        assert all(w==['setItem',ROUTES] for w in page.evaluate('window.__routeSelectionWrites'))
        before=after
        panel(page,'Метки')
        mark=page.locator('.personal-panel .marker-form:visible')
        expect(mark.get_by_role('heading',name='Редактирование метки')).to_be_visible()
        expect(mark.get_by_label('Название')).to_have_value('QA unsaved marker')
        form_values(mark,(13419.25,6358.75))
        form=route_form(page)
        set_form(form,MANUAL)
    if baseline:
        assert saved(page)==before and page.evaluate('window.__routeSelectionWrites')==[]
        print(f'{page.viewport_size} BASELINE #22: exact quick/pasted pump selected, no route fill control, manual X/Z unchanged and no private writes',flush=True)
        return
    # An existing-point edit cannot be overwritten by selection transfer.
    page.locator('.route-edit-list li').first.locator('.marker-focus').click()
    expect(form.get_by_role('heading',name='Изменить точку 1')).to_be_visible()
    expect(select_button(form)).to_have_count(0)
    form_values(form,(expected[0]['x'],expected[0]['z']))
    form.get_by_role('button',name='Отменить изменение точки',exact=True).click()
    expect(select_button(form)).to_be_visible()
    # Fit clears selection; merely having a displayed center is insufficient.
    close=page.get_by_role('button',name='Закрыть панель карты',exact=True)
    if close.is_visible():close.click()
    page.get_by_role('button',name='Вся область',exact=True).click()
    expect(page.locator('.coordinate-value')).to_contain_text('Центр')
    form=route_form(page)
    expect(select_button(form)).to_have_count(0)
    assert saved(page)==before
    # A previous region point must not fill a valid-looking coordinate in a different world.
    paste_pump(page)
    form=route_form(page)
    expect(select_button(form)).to_be_visible()
    close=page.get_by_role('button',name='Закрыть панель карты',exact=True)
    if close.is_visible():close.click()
    page.get_by_role('combobox',name='Регион',exact=True).select_option('livonia')
    expect(page.locator('.coordinate-value')).to_contain_text('Центр',timeout=30000)
    form=route_form(page)
    expect(select_button(form)).to_have_count(0)
    form_values(form,(0,0))
    assert saved(page)[ROUTES]==before[ROUTES]
    assert saved(page)[h['MARKS']]==before[h['MARKS']]
    panel(page,'Поиск')
    page.get_by_label('X / Z (м)',exact=True).fill('X 2173.9 · Z 7460.7')
    page.get_by_role('button',name='Перейти',exact=True).click()
    coords(page,(2173.9,7460.7))
    form=route_form(page)
    form_values(form,(0,0))
    expect(select_button(form)).to_contain_text('X 2173.9 · Z 7460.7')
    li_before=saved(page)
    select_button(form).click()
    form_values(form,(2173.9,7460.7))
    assert saved(page)==li_before
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
    assert not errors,errors
    print(f'{page.viewport_size} worker={worker}: quick/paste exact fill, explicit add only, edit/no-selection/region guard, protected marker and saved routes untouched',flush=True)

if __name__=='__main__':
    baseline=os.environ.get('DAYZ_EXPECT_BASELINE')=='1'
    with sync_playwright() as pw:
        widths=[(320,700),(390,844)] if baseline else [(320,700),(390,844),(1440,900)]
        for w,hh in widths:
            browser=pw.chromium.launch(executable_path=EXE,args=ARGS,proxy=PROXY)
            try:
                ctx=browser.new_context(viewport={'width':w,'height':hh},service_workers='block',ignore_https_errors=bool(PROXY))
                seed(ctx);run(ctx.new_page(),baseline=baseline)
            finally:browser.close()
        if not baseline and os.environ.get('DAYZ_SKIP_ACTIVE_WORKER')!='1' and not PROXY:
            for w,hh in [(320,700),(390,844)]:
                with tempfile.TemporaryDirectory(prefix='dayz-route-selection-') as profile:
                    ctx=pw.chromium.launch_persistent_context(profile,executable_path=EXE,args=ARGS,viewport={'width':w,'height':hh})
                    seed(ctx)
                    try:run(ctx.pages[0],worker=True)
                    finally:ctx.close()
