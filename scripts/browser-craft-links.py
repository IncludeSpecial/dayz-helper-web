"""CE-to-craft exact bag links using fresh synthetic browser profiles.
DAYZ_BASE_URL=http://127.0.0.1:3100 DAYZ_CHROMIUM=/tmp/chromium python -u scripts/browser-craft-links.py
"""
import os,tempfile,json
from playwright.sync_api import sync_playwright,expect
BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
ARGS=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']
PROXY={'server':os.environ['HTTPS_PROXY']} if BASE.startswith('https') and 'HTTPS_PROXY' in os.environ else None
URL=BASE+'/map?region=chernarus&mode=cartographic&x=13575&z=6480&zoom=0'
BAGS=[('CourierBag','craftcourierbag','Сумка из мешковины',['BurlapSack','Rope']),('ImprovisedBag','craftimprovisedbag','Самодельный рюкзак',['WoodenStick','CourierBag'])]
FAV='dayz-craft-favorites-v1'
FAV_RAW='["craftimprovisedbag"]'
def state(page):
    return page.evaluate("""Object.fromEntries(Object.entries(localStorage).filter(([k])=>k.startsWith('dayz-map-')||k.startsWith('dayz-native-map-')||k==='dayz-craft-favorites-v1'))""")
def card_for(page,cls):
    page.get_by_label('Предмет',exact=True).fill(cls)
    page.locator('.loot-panel .marker-focus').filter(has=page.get_by_text(cls,exact=True)).click()
    card=page.locator('.loot-panel .item-card')
    expect(card.get_by_role('heading',name=cls,exact=True)).to_be_visible(timeout=30000)
    return card
def verify_recipe(page,cls,id,title,ingredients):
    card=page.locator('.craft-card')
    expect(card).to_have_count(1,timeout=30000)
    target=page.locator('#recipe-'+id)
    expect(target).to_be_visible()
    expect(target.get_by_role('heading',name=title,exact=True)).to_be_visible()
    expect(target.locator('.craft-results code')).to_have_text(cls)
    for ingredient in ingredients:expect(target.locator('.craft-ingredients code').filter(has_text=ingredient)).to_have_count(1)
    expect(page.get_by_role('region',name='Рецепт по ссылке')).to_be_visible()
    expect(page.get_by_role('region',name='Фильтры справочника')).to_have_count(0)
    expect(page.get_by_role('button',name=('Убрать из избранного: ' if cls=='ImprovisedBag' else 'Добавить в избранное: ')+title)).to_have_attribute('aria-pressed','true' if cls=='ImprovisedBag' else 'false',timeout=30000)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
    assert page.evaluate("(key)=>localStorage.getItem(key)",FAV)==FAV_RAW
def run(p,w,h):
    b=p.chromium.launch(executable_path=EXE,args=ARGS,proxy=PROXY)
    c=b.new_context(viewport={'width':w,'height':h},service_workers='block',ignore_https_errors=bool(PROXY))
    c.add_init_script('try { if (location.origin === '+json.dumps(BASE)+') Object.entries('+json.dumps({FAV:FAV_RAW})+').forEach(([k,v])=>{if(localStorage.getItem(k)===null)localStorage.setItem(k,v)}) } catch {}')
    pg=c.new_page();req=[];errors=[]
    pg.on('request',lambda r:req.append(r.url));pg.on('pageerror',lambda e:errors.append(str(e)))
    try:
        pg.goto(URL,wait_until='domcontentloaded',timeout=90000)
        expect(pg.locator('.coordinate-value')).to_contain_text('13575',timeout=90000)
        expect(pg.locator('.map-scale')).to_have_text('1 м/px',timeout=30000)
        pg.wait_for_timeout(1600)
        assert not any('/maps/data/chernarus-items.json' in x or '/craft?recipe=' in x or '/craft-recipes.json' in x for x in req),req
        pg.get_by_role('button',name='Поиск на карте',exact=True).click()
        pg.locator('#map-panel .panel-tabs').get_by_role('button',name='Лут',exact=True).click()
        expect(pg.get_by_label('Предмет',exact=True)).to_be_visible(timeout=30000)
        assert len([x for x in req if '/maps/data/chernarus-items.json' in x])==1
        # Similar and concrete ingredient cases must never inherit a recipe link.
        for unsupported in ['FurCourierBag','Rope']:
            card=card_for(pg,unsupported)
            expect(card.get_by_role('link',name='Как изготовить')).to_have_count(0)
        # Exact map link is native (no prefetch), keeps map tab alive and opens
        # a validated recipe independent of filters or favorites.
        for cls,id,title,ingredients in BAGS:
            card=card_for(pg,cls)
            expect(card).to_contain_text('Nominal = 0')
            link=card.get_by_role('link',name='Как изготовить (в новой вкладке)',exact=True)
            expect(link).to_have_attribute('href','/craft?recipe='+id)
            expect(link).to_have_attribute('target','_blank')
            expect(link).to_have_attribute('rel','noopener noreferrer')
            assert pg.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
            before=state(pg)
            camera=pg.locator('.coordinate-value').inner_text()
            with pg.expect_popup(timeout=30000) as opened:link.click()
            recipe=opened.value;recipe.on('pageerror',lambda e:errors.append(str(e)))
            try:
                recipe.wait_for_load_state('domcontentloaded',timeout=90000)
                expect(recipe).to_have_url(BASE+'/craft?recipe='+id)
                verify_recipe(recipe,cls,id,title,ingredients)
                assert recipe.evaluate('()=>window.opener===null')
                # Returning to the normal list and browser history preserves
                # temporary query/category/favorites filters, while the link
                # itself selects exactly one independent recipe.
                recipe.get_by_role('link',name='Все рецепты',exact=True).click()
                expect(recipe).to_have_url(BASE+'/craft')
                expect(recipe.locator('.craft-card')).to_have_count(23,timeout=30000)
                search=recipe.locator('#craft-search')
                cat=recipe.locator('#craft-category')
                fav=recipe.get_by_role('button',name='Только избранное')
                search.fill('мешковины');cat.select_option('equipment');fav.click()
                expect(recipe.locator('.craft-card')).to_have_count(1)
                expect(recipe.locator('.craft-card')).to_contain_text('Самодельный рюкзак')
                recipe.go_back(wait_until='domcontentloaded')
                verify_recipe(recipe,cls,id,title,ingredients)
                recipe.go_forward(wait_until='domcontentloaded')
                expect(search).to_have_value('мешковины')
                expect(cat).to_have_value('equipment')
                expect(fav).to_have_attribute('aria-pressed','true')
                expect(recipe.locator('.craft-card')).to_have_count(1)
                assert recipe.evaluate("(key)=>localStorage.getItem(key)",FAV)==FAV_RAW
            finally:recipe.close()
            expect(pg.locator('.loot-panel .item-card h3')).to_have_text(cls)
            expect(pg.get_by_label('Предмет',exact=True)).to_have_value(cls)
            expect(pg.locator('.coordinate-value')).to_have_text(camera)
            expect(pg.locator('.map-scale')).to_have_text('1 м/px')
            assert state(pg)==before,(before,state(pg))
            assert not any('/craft?recipe=' in x or '/craft-recipes.json' in x for x in req),req
        # Direct URL, unknown and duplicate query values. No broad guess,
        # no favorite mutation. No browser history needed for a direct link.
        direct=c.new_page()
        try:
            direct.goto(BASE+'/craft?recipe=craftcourierbag',wait_until='domcontentloaded',timeout=90000)
            verify_recipe(direct,*BAGS[0])
            for bad in ['craftcourier','CraftCourierBag','constructor','craftcourierbag&recipe=craftimprovisedbag','']:
                direct.goto(BASE+'/craft?recipe='+bad,wait_until='domcontentloaded',timeout=90000)
                expect(direct.get_by_text('Рецепт по этой ссылке не найден. Показан обычный справочник.',exact=True)).to_be_visible(timeout=30000)
                expect(direct.locator('.craft-card')).to_have_count(23)
                assert direct.evaluate("(key)=>localStorage.getItem(key)",FAV)==FAV_RAW
        finally:direct.close()
        assert not errors,errors
        print(f'{w}x{h}: two exact CE/Craft links with preserved map and favorites/query history; unsupported/invalid direct routes and cold-request isolation',flush=True)
    finally:b.close()
def active_worker(p):
    with tempfile.TemporaryDirectory(prefix='dayz-craft-worker-') as profile:
        ctx=p.chromium.launch_persistent_context(profile,executable_path=EXE,args=ARGS,viewport={'width':390,'height':844})
        ctx.add_init_script('try { if (location.origin === '+json.dumps(BASE)+') Object.entries('+json.dumps({FAV:FAV_RAW})+').forEach(([k,v])=>{if(localStorage.getItem(k)===null)localStorage.setItem(k,v)}) } catch {}')
        try:
            page=ctx.pages[0];page.goto(BASE+'/craft',wait_until='domcontentloaded',timeout=90000)
            page.wait_for_function("async()=>{const r=await navigator.serviceWorker.ready;return r.active?.state==='activated'}",timeout=60000)
            page.wait_for_timeout(1000);page.reload(wait_until='domcontentloaded')
            page.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
            page.goto(URL,wait_until='domcontentloaded',timeout=90000)
            expect(page.locator('.coordinate-value')).to_contain_text('13575',timeout=90000)
            page.get_by_role('button',name='Поиск на карте',exact=True).click()
            page.locator('#map-panel .panel-tabs').get_by_role('button',name='Лут',exact=True).click()
            card=card_for(page,'CourierBag');before=state(page)
            with page.expect_popup(timeout=30000) as opened:card.get_by_role('link',name='Как изготовить (в новой вкладке)',exact=True).click()
            recipe=opened.value;recipe.wait_for_load_state('domcontentloaded',timeout=90000)
            recipe.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
            verify_recipe(recipe,*BAGS[0]);recipe.reload(wait_until='domcontentloaded')
            recipe.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
            verify_recipe(recipe,*BAGS[0])
            recipe.close();expect(card.get_by_role('heading',name='CourierBag',exact=True)).to_be_visible()
            assert before==state(page)
            print('390 active worker: map → exact recipe popup, reload retains exact card and original map; favorites unchanged',flush=True)
        finally:ctx.close()
if __name__=='__main__':
    with sync_playwright() as p:
        for w,h in [(320,700),(390,844)]:run(p,w,h)
        if os.environ.get('DAYZ_SKIP_ACTIVE_WORKER')!='1' and not PROXY:active_worker(p)
