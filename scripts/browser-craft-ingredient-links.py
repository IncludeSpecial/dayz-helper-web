"""Exact recipe ingredient -> regional CE navigation with synthetic browser state."""
import os,tempfile,json
from playwright.sync_api import sync_playwright,expect
BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
ARGS=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']
PROXY={'server':os.environ['HTTPS_PROXY']} if BASE.startswith('https') and 'HTTPS_PROXY' in os.environ else None
FAV='dayz-craft-favorites-v1'
SEED={
 FAV:'["craftcourierbag","craftimprovisedbag"]',
 'dayz-map-workspace-v1':'{"region":"chernarus","mode":"cartographic"}',
 'dayz-map-layers:sakhal':'["medic","fuel"]',
 'dayz-map-tiers:sakhal':'true',
 'dayz-map-layers:chernarus':'["fuel","water"]',
 'dayz-map-tiers:chernarus':'false',
 'dayz-map-neutral-cartography-v1':'{"enabled":true,"layers":["tier","poi:water","natural:sea"]}',
 'dayz-map-cartography-v1':'{"enabled":false,"layers":[]}',
 'dayz-map-layers:livonia':'["medic","fuel"]',
 'dayz-map-tiers:livonia':'false',
 'dayz-map-layers:nasdara':'["medic","fuel"]',
 'dayz-map-tiers:nasdara':'true',
}
for region,size in [('chernarus',15360),('livonia',12800),('sakhal',15360),('nasdara',16384)]:
    SEED['dayz-native-map-v2:'+region]=json.dumps({'extent':{'width':size,'height':size},'markers':[{'id':'synthetic-marker','label':'Контроль','x':2000.5,'y':2001.25}]},ensure_ascii=False,separators=(',',':'))
    SEED['dayz-map-routes-v1:'+region]=json.dumps({'routes':[{'id':'synthetic-route','name':'Контроль','points':[{'x':2000.5,'z':2001.25},{'x':2005,'z':2008}]}],'draft':{'id':None,'name':'Черновик','points':[{'x':2000.5,'z':2001.25}]}},ensure_ascii=False,separators=(',',':'))
def init_script(ctx):
    ctx.add_init_script('try { if (location.origin === '+json.dumps(BASE)+') Object.entries('+json.dumps(SEED)+').forEach(([k,v])=>{if(localStorage.getItem(k)===null)localStorage.setItem(k,v)}) } catch {}'+''' ;(() => {window.__qaStorageWrites=[];for(const name of ['setItem','removeItem','clear']){const fn=Storage.prototype[name];Storage.prototype[name]=function(...args){if(this===localStorage)window.__qaStorageWrites.push([name,...args]);return fn.apply(this,args)}}})()''')
def state(page):
    return page.evaluate("""Object.fromEntries(Object.entries(localStorage).filter(([k])=>k.startsWith('dayz-map-')||k.startsWith('dayz-native-map-')||k==='dayz-craft-favorites-v1'))""")
def untouched(pg):
    writes=pg.evaluate("""window.__qaStorageWrites.filter(([op,k])=>op==='clear'||k.startsWith('dayz-map-')||k.startsWith('dayz-native-map-')||k==='dayz-craft-favorites-v1')""")
    assert not writes,writes
def card_expected(pg,region,name,nominal,tags):
    expect(pg.get_by_role('combobox',name='Регион',exact=True)).to_have_value(region,timeout=90000)
    expect(pg.get_by_role('region',name='Справочник лута')).to_be_visible(timeout=90000)
    expect(pg.get_by_label('Предмет',exact=True)).to_have_value(name,timeout=90000)
    results=pg.locator('.loot-panel .marker-focus')
    expect(results).to_have_count(1,timeout=90000)
    expect(results.first).to_have_attribute('aria-pressed','true')
    card=pg.locator('.loot-panel .item-card')
    expect(card.get_by_role('heading',name=name,exact=True)).to_be_visible()
    mins={'Rope':{'chernarus':80,'livonia':50,'sakhal':70,'nasdara':53},'SewingKit':{'chernarus':80,'livonia':55}}
    expect(card.locator('.item-details dd').last).to_have_text(f'{nominal} / {mins[name][region]}')
    expect(card.locator('.item-details dd').nth(1)).to_have_text(', '.join(tags))
    expect(card.get_by_role('button',name='Показать потенциальные категории')).to_have_attribute('aria-pressed','false')
    if region=='sakhal':
        expect(card.get_by_role('button',name='Скрыть зоны Tier')).to_have_attribute('aria-pressed','true')
    assert pg.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
    pg.wait_for_timeout(1200)
    untouched(pg)
    return card
def run(p,w,h):
    b=p.chromium.launch(executable_path=EXE,args=ARGS,proxy=PROXY)
    c=b.new_context(viewport={'width':w,'height':h},service_workers='block',ignore_https_errors=bool(PROXY))
    init_script(c);req=[];errors=[]
    c.on('page',lambda page:page.on('pageerror',lambda e:errors.append(str(e))))
    pg=c.new_page();pg.on('request',lambda r:req.append(r.url))
    try:
        pg.goto(BASE+'/craft',wait_until='domcontentloaded',timeout=90000)
        expect(pg.locator('.craft-card')).to_have_count(23,timeout=30000)
        expect(pg.locator('#ingredient-region')).to_have_value('')
        expect(pg.locator('.craft-ingredient-link')).to_have_count(0)
        expect(pg.get_by_role('button',name='Убрать из избранного: Сумка из мешковины')).to_have_attribute('aria-pressed','true',timeout=30000)
        assert not any('/maps/data/' in u or u.startswith(BASE+'/map?') for u in req),req
        search=pg.locator('#craft-search');cat=pg.locator('#craft-category');fav=pg.get_by_role('button',name='Только избранное')
        search.fill('мешковины');cat.select_option('equipment');fav.click()
        expect(pg.locator('.craft-card')).to_have_count(2)
        pg.locator('#ingredient-region').select_option('sakhal')
        target=pg.locator('#recipe-craftcourierbag')
        link=target.get_by_role('link',name='Конфигурация CE: Rope (в новой вкладке)',exact=True)
        expect(link).to_have_attribute('href','/map?region=sakhal&ingredient=Rope')
        expect(link).to_have_attribute('target','_blank');expect(link).to_have_attribute('rel','noopener noreferrer')
        expect(pg.locator('#recipe-craftimprovisedbag .craft-ingredient-link')).to_have_count(0)
        assert pg.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
        if w<400:assert pg.get_by_role('region',name='Поиск ингредиентов на карте').bounding_box()['height']<=180
        before=state(pg)
        with pg.expect_popup(timeout=30000) as opened: link.click()
        m=opened.value
        try:
            m.wait_for_load_state('domcontentloaded',timeout=90000)
            expect(m).to_have_url(BASE+'/map?region=sakhal&ingredient=Rope')
            assert m.evaluate('window.opener===null')
            card=card_expected(m,'sakhal','Rope',80,['Industrial','Farm','Coast'])
            default_legend=m.locator('.map-legend li').all_text_contents()
            categories=card.locator('.candidate-categories li').all_text_contents()
            assert categories and sorted(categories)!=sorted(default_legend)
            card.get_by_role('button',name='Показать потенциальные категории').click()
            expect(card.get_by_role('button',name='Снять временный фильтр')).to_have_attribute('aria-pressed','true')
            expect(m.locator('.workspace-banner').filter(has_text='Временный фильтр местности: Rope')).to_contain_text('Не показывает реальные позиции предмета.')
            expect(m.locator('.map-legend li')).to_have_count(len(categories))
            assert sorted(m.locator('.map-legend li').all_text_contents())==sorted(categories)
            card.get_by_role('button',name='Снять временный фильтр').click()
            expect(card.get_by_role('button',name='Показать потенциальные категории')).to_have_attribute('aria-pressed','false')
            expect(m.locator('.workspace-banner').filter(has_text='Временный фильтр местности: Rope')).to_have_count(0)
            assert m.locator('.map-legend li').all_text_contents()==default_legend
            untouched(m)
            assert state(pg)==before,(state(pg),before)
            m.reload(wait_until='domcontentloaded',timeout=90000)
            card_expected(m,'sakhal','Rope',80,['Industrial','Farm','Coast'])
            assert state(pg)==before,(state(pg),before)
            # Explicitly editing the field exits exact link mode and does
            # not retain the old selected item card.
            m.get_by_label('Предмет',exact=True).fill('SewingKit')
            expect(m.locator('.loot-panel .item-card')).to_have_count(0)
            expect(m.locator('.loot-panel .marker-focus')).not_to_have_count(0)
            # Region change clears the direct ingredient instead of
            # silently reinterpreting it for a different CE table.
            m.get_by_role('combobox',name='Регион',exact=True).select_option('livonia')
            expect(m.get_by_label('Предмет',exact=True)).to_have_value('',timeout=30000)
            expect(m.locator('.loot-panel .item-card')).to_have_count(0)
        finally:m.close()
        expect(search).to_have_value('мешковины');expect(cat).to_have_value('equipment');expect(fav).to_have_attribute('aria-pressed','true')
        expect(pg.locator('#ingredient-region')).to_have_value('sakhal');expect(pg.locator('.craft-card')).to_have_count(2)
        assert pg.evaluate("(key)=>localStorage.getItem(key)",FAV)==SEED[FAV]
        # Same-Craft browser back/forward retains local region and filters.
        direct= c.new_page()
        direct.goto(BASE+'/craft?recipe=craftcourierbag',wait_until='domcontentloaded',timeout=90000)
        expect(direct.locator('.craft-card')).to_have_count(1,timeout=30000)
        direct.locator('#ingredient-region').select_option('chernarus')
        direct.get_by_role('link',name='Все рецепты').click()
        expect(direct.locator('.craft-card')).to_have_count(23)
        expect(direct.locator('#ingredient-region')).to_have_value('chernarus')
        direct.go_back(wait_until='domcontentloaded')
        expect(direct.locator('.craft-card')).to_have_count(1)
        expect(direct.locator('#ingredient-region')).to_have_value('chernarus')
        direct.go_forward(wait_until='domcontentloaded')
        expect(direct.locator('#ingredient-region')).to_have_value('chernarus')
        direct.close()
        assert not any('/maps/data/' in u or u.startswith(BASE+'/map?') for u in req),req
        # Direct URL should honor explicit selected region, not last selected
        # or similar item. Positive CE values differ from Sakhal.
        for region,nominal,tags in [('chernarus',100,['Industrial','Farm']),('livonia',70,['Industrial','Farm']),('nasdara',66,['Industrial','Farm'])]:
            prior=state(pg)
            m=c.new_page()
            m.goto(BASE+'/map?region='+region+'&ingredient=Rope',wait_until='domcontentloaded',timeout=90000)
            card_expected(m,region,'Rope',nominal,tags)
            expect(m.locator('.item-details dd').nth(1)).not_to_contain_text('Coast')
            assert state(pg)==prior,(state(pg),prior)
            # Even the camera link from this temporary view does not publish
            # the search field or private data.
            m.get_by_role('button',name='Ссылка на карту',exact=True).click()
            expect(m.locator('.share-box input')).to_be_visible(timeout=30000)
            assert 'ingredient=' not in m.locator('.share-box input').input_value()
            untouched(m)
            assert state(pg)==prior,(state(pg),prior)
            m.close()
        for region,nominal,tags in [('chernarus',100,['Town','Village']),('livonia',75,['Village'])]:
            prior=state(pg)
            m=c.new_page()
            m.goto(BASE+'/map?region='+region+'&ingredient=SewingKit',wait_until='domcontentloaded',timeout=90000)
            card_expected(m,region,'SewingKit',nominal,tags)
            assert state(pg)==prior,(state(pg),prior)
            m.close()
        # A failed saved CH cartographic Tier overlay is disabled in this
        # temporary tab only. Saved preset bytes must remain intact.
        pg.evaluate("()=>localStorage.setItem('dayz-map-workspace-v1','{\"region\":\"chernarus\",\"mode\":\"cartographic\"}')")
        prior=state(pg)
        m=c.new_page();tier_requests=[]
        def block_tier(r):
            tier_requests.append(r.request.url);r.abort()
        m.route('**/maps/data/chernarus-tiers.webp',block_tier)
        m.goto(BASE+'/map?region=chernarus&ingredient=Rope',wait_until='domcontentloaded',timeout=90000)
        card_expected(m,'chernarus','Rope',100,['Industrial','Farm'])
        assert tier_requests,tier_requests
        assert state(pg)==prior,(state(pg),prior)
        m.close()
        # Invalid/unknown/mixed queries must not auto-open nor fetch the CE
        # item table. Full region geometry fetch alone is normal map behavior.
        for bad in ['ingredient=Rope','region=chernarus&ingredient=rope',
                    'region=chernarus&ingredient=CourierBag','region=chernarus&region=sakhal&ingredient=Rope',
                    'region=chernarus&ingredient=Rope&ingredient=SewingKit','region=chernarus&ingredient=Rope&mode=cartographic']:
            prior=state(pg)
            m=c.new_page();seen=[];m.on('request',lambda r:seen.append(r.url))
            m.goto(BASE+'/map?'+bad,wait_until='domcontentloaded',timeout=90000)
            expect(m.get_by_text('Ссылка на ингредиент CE не распознана. Открыта обычная карта.',exact=True)).to_be_visible(timeout=30000)
            expect(m.locator('.native-map')).to_be_visible(timeout=30000)
            m.wait_for_timeout(800)
            expect(m.locator('.loot-panel')).to_have_count(0)
            assert not any(u.endswith('-items.json') for u in seen),seen
            untouched(m)
            assert state(pg)==prior,(state(pg),prior)
            m.close()
        # A stale regional CE file cannot turn the exact lookup into
        # a partial or parent-class match.
        for fake_data in [
            {'revision':'7d5a0298ed1382d36e1d95c86f4b88b981961a5f','items':[{'id':'Rope','nominal':100,'candidateCategories':['farm']}]},
            {'revision':'older-version','items':[{'id':'Rope','nominal':100,'min':80,'category':'tools','usages':['Farm'],'values':[],'tags':[],'candidateCategories':['farm']}]},
        ]:
            prior=state(pg)
            m=c.new_page()
            m.route('**/maps/data/chernarus-items.json',lambda r:r.fulfill(status=200,content_type='application/json',body=json.dumps(fake_data)))
            m.goto(BASE+'/map?region=chernarus&ingredient=Rope',wait_until='domcontentloaded',timeout=90000)
            expect(m.get_by_text('Точная запись с целевым запасом и категориями CE в текущей ревизии не подтверждена.',exact=True)).to_be_visible(timeout=30000)
            expect(m.locator('.loot-panel .item-card')).to_have_count(0)
            untouched(m)
            assert state(pg)==prior,(state(pg),prior)
            m.close()
        assert not errors,errors
        print(f'{w}x{h}: exact region lookup, invalid/stale fallback, new-tab isolation, existing filters/favorites and preferences, no prefetch',flush=True)
    finally:b.close()
def active_worker(p):
    with tempfile.TemporaryDirectory(prefix='dayz-ingredient-worker-') as profile:
        ctx=p.chromium.launch_persistent_context(profile,executable_path=EXE,args=ARGS,viewport={'width':390,'height':844})
        init_script(ctx)
        try:
            errors=[];ctx.on('page',lambda pg:pg.on('pageerror',lambda e:errors.append(str(e))))
            page=ctx.pages[0];page.on('pageerror',lambda e:errors.append(str(e)));page.goto(BASE+'/craft?recipe=craftcourierbag',wait_until='domcontentloaded',timeout=90000)
            page.wait_for_function("async()=>{const r=await navigator.serviceWorker.ready;return r.active?.state==='activated'}",timeout=60000)
            page.wait_for_timeout(1000);page.reload(wait_until='domcontentloaded')
            page.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
            page.locator('#ingredient-region').select_option('sakhal');before=state(page)
            with page.expect_popup(timeout=30000) as opened:page.get_by_role('link',name='Конфигурация CE: Rope (в новой вкладке)',exact=True).click()
            m=opened.value
            m.wait_for_load_state('domcontentloaded',timeout=90000)
            m.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
            card_expected(m,'sakhal','Rope',80,['Industrial','Farm','Coast'])
            m.reload(wait_until='domcontentloaded')
            m.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
            card_expected(m,'sakhal','Rope',80,['Industrial','Farm','Coast'])
            m.close();expect(page.locator('#ingredient-region')).to_have_value('sakhal');assert state(page)==before,(state(page),before)
            assert not errors,errors
            print('390 active worker: exact ingredient new tab/reload preserved regional CE, no preference mutation',flush=True)
        finally:ctx.close()
if __name__=='__main__':
    with sync_playwright() as p:
        for w,h in ([(1440,900)] if os.environ.get('DAYZ_INGREDIENT_DESKTOP_ONLY')=='1' else [(320,700),(390,844)]):run(p,w,h)
        if os.environ.get('DAYZ_SKIP_ACTIVE_WORKER')!='1' and not PROXY:active_worker(p)
