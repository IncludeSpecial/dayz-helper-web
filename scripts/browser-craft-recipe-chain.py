"""Exact same-tab Craft ingredient links and private-state/filter regressions.
DAYZ_BASE_URL=http://127.0.0.1:3100 DAYZ_CHROMIUM=/tmp/chromium python -u scripts/browser-craft-recipe-chain.py
"""
import os,json,tempfile
from playwright.sync_api import sync_playwright,expect
BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
ARGS=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']
PROXY={'server':os.environ['HTTPS_PROXY']} if BASE.startswith('https') and 'HTTPS_PROXY' in os.environ else None
FAV='dayz-craft-favorites-v1'
PAIRS=[
    ('craftwoodencrate','Деревянный ящик','tools','WoodenPlank','craftwoodenplank','Изготовление досок'),
    ('craftimprovisedbag','Самодельный рюкзак','equipment','CourierBag','craftcourierbag','Сумка из мешковины'),
    ('craftarmbandrag','Белая нарукавная повязка','equipment','Rag','craftrag','Получение тряпок'),
]
# These are entirely synthetic state fixtures, never user browser data.
SEED={
    FAV:json.dumps([r[0] for r in PAIRS],separators=(',',':')),
    'dayz-map-workspace-v1':'{"region":"livonia","mode":"schematic"}',
    'dayz-map-layers:chernarus':'["fuel","water"]',
    'dayz-map-tiers:chernarus':'false',
    'dayz-map-routes-v1:chernarus':'{"routes":[],"draft":{"id":null,"name":"Fixture","points":[{"x":1,"z":2}]}}',
    'dayz-native-map-v2:chernarus':'{"extent":{"width":15360,"height":15360},"markers":[{"id":"fixture","label":"local","x":1,"y":2}]}',
}
def init(ctx):
    ctx.add_init_script('''try { if (location.origin === '''+json.dumps(BASE)+''') {
      Object.entries('''+json.dumps(SEED)+''').forEach(([k,v])=>{if(localStorage.getItem(k)===null)localStorage.setItem(k,v)});
      window.__craftWrites=[];window.__craftSession=Math.random().toString();
      const tracked=k=>k.startsWith('dayz-map-')||k.startsWith('dayz-native-map-')||k==='dayz-craft-favorites-v1';
      const originalSet=Storage.prototype.setItem, originalRemove=Storage.prototype.removeItem;
      Storage.prototype.setItem=function(k,v){if(this===localStorage&&tracked(k))window.__craftWrites.push(['set',k]);return originalSet.call(this,k,v)};
      Storage.prototype.removeItem=function(k){if(this===localStorage&&tracked(k))window.__craftWrites.push(['remove',k]);return originalRemove.call(this,k)};
    }} catch {}''')
def verify_state(page):
    assert page.evaluate('''() => Object.fromEntries(Object.entries(localStorage).filter(([k])=>k.startsWith('dayz-map-')||k.startsWith('dayz-native-map-')||k==='dayz-craft-favorites-v1'))''')==SEED
    assert page.evaluate('()=>window.__craftWrites')==[]
def check_width(page):
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
    bad=page.locator('.craft-recipe-link').evaluate_all('''nodes=>nodes.flatMap(e=>{const r=e.getBoundingClientRect();return r.width>0&&(r.height<44||e.scrollWidth>e.clientWidth+1||r.left< -1||r.right>innerWidth+1)?[{w:r.width,h:r.height,left:r.left,right:r.right,scroll:e.scrollWidth,client:e.clientWidth}]:[]})''')
    assert not bad,bad
def exact_target(page,id,title,cls):
    expect(page).to_have_url(BASE+'/craft?recipe='+id)
    expect(page.locator('.craft-card')).to_have_count(1,timeout=30000)
    card=page.locator('#recipe-'+id)
    expect(card.get_by_role('heading',name=title,exact=True)).to_be_visible()
    expect(card.locator('.craft-results code')).to_have_text(cls)
    expect(page.get_by_role('region',name='Рецепт по ссылке')).to_be_visible()
    expect(page.get_by_role('region',name='Фильтры справочника')).to_have_count(0)
    expect(page.get_by_role('button',name='Добавить в избранное: '+title)).to_have_attribute('aria-pressed','false',timeout=30000)
    expect(card.get_by_role('link',name='Проверить скрипт')).to_have_attribute('href',f'https://github.com/BohemiaInteractive/DayZ-Script-Diff/blob/806f1085c4f350b96ea2adfb314d16738f634659/scripts/4_world/classes/recipes/recipes/{id}.c')
    check_width(page);verify_state(page)
    return card
def full_chain(page,worker=False):
    req=[];errors=[]
    page.on('request',lambda r:req.append(r.url));page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(BASE+'/craft',wait_until='domcontentloaded',timeout=90000)
    if worker:
        page.wait_for_function("async()=>{const r=await navigator.serviceWorker.ready;return r.active?.state==='activated'}",timeout=60000)
        page.wait_for_timeout(1000);page.reload(wait_until='domcontentloaded',timeout=90000)
        page.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
    expect(page.locator('.craft-card')).to_have_count(23,timeout=90000)
    expect(page.locator('#ingredient-region')).to_have_value('')
    expect(page.locator('.craft-ingredient-link')).to_have_count(0)
    expect(page.locator('.craft-recipe-link')).to_have_count(3)
    # Verify each exact link even without a CE region selected.
    for source,title,cat,cls,target,target_title in PAIRS:
        link=page.locator('#recipe-'+source).get_by_role('link',name='Как изготовить: '+cls,exact=True)
        expect(link).to_have_attribute('href','/craft?recipe='+target)
        expect(link).to_contain_text('Как изготовить')
        expect(link.locator('code')).to_have_text(cls)
        assert not link.get_attribute('target')
    page.wait_for_timeout(1000)
    assert not any('/maps/data/' in u or '/craft?recipe=' in u or '/craft-recipes.json' in u for u in req),req
    check_width(page);verify_state(page)
    page.locator('#ingredient-region').select_option('chernarus')
    count=page.locator('.craft-ingredient-link').evaluate_all("els=>new Set(els.map(e=>new URL(e.href).searchParams.get('ingredient'))).size")
    assert count==18,count
    expect(page.locator('.craft-recipe-link')).to_have_count(3)
    # No unsupported subclass/abstract/missing ingredient gets a navigation link.
    for cls in ['Nail','Inventory_Base','NailBox','WoodenLog','WoodenStick']:
        expect(page.get_by_role('link',name='Как изготовить: '+cls,exact=True)).to_have_count(0)
    expect(page.locator('#recipe-craftimprovisedbag .craft-notes')).to_contain_text('Сумка должна быть пустой.')
    search=page.locator('#craft-search');category=page.locator('#craft-category')
    favorite=page.get_by_role('button',name='Только избранное')
    favorite.click()
    expect(favorite).to_have_attribute('aria-pressed','true')
    session=page.evaluate('()=>window.__craftSession')
    for source,title,cat,cls,target,target_title in PAIRS:
        search.fill(title);category.select_option(cat)
        expect(page.locator('.craft-card')).to_have_count(1)
        expect(page.locator('#recipe-'+source)).to_be_visible()
        link=page.locator('#recipe-'+source).get_by_role('link',name='Как изготовить: '+cls,exact=True)
        link.click()
        card=exact_target(page,target,target_title,cls)
        expect(page.locator('#ingredient-region')).to_have_value('chernarus')
        assert page.evaluate('()=>window.__craftSession')==session, 'chain navigated to a new document'
        if cls=='WoodenPlank':
            expect(card.locator('.craft-results')).to_contain_text('4 доски')
            for saw in ['Hacksaw','HandSaw']:
                expect(card.get_by_role('link',name='Конфигурация CE: '+saw+' (в новой вкладке)',exact=True)).to_have_attribute('href','/map?region=chernarus&ingredient='+saw)
        elif cls=='CourierBag':
            expect(card.get_by_role('link',name='Конфигурация CE: Rope (в новой вкладке)',exact=True)).to_be_visible()
        else:
            expect(card.locator('.craft-notes')).to_contain_text('Не вся одежда разрешена.')
        page.go_back(wait_until='domcontentloaded')
        expect(page).to_have_url(BASE+'/craft')
        expect(search).to_have_value(title)
        expect(category).to_have_value(cat)
        expect(favorite).to_have_attribute('aria-pressed','true')
        expect(page.locator('.craft-card')).to_have_count(1)
        expect(page.locator('#ingredient-region')).to_have_value('chernarus')
        page.go_forward(wait_until='domcontentloaded')
        exact_target(page,target,target_title,cls)
        page.go_back(wait_until='domcontentloaded')
        expect(page.locator('#recipe-'+source)).to_be_visible()
        expect(search).to_have_value(title)
        expect(page.locator('#ingredient-region')).to_have_value('chernarus')
        verify_state(page);check_width(page)
    # A direct consumer URL yields its same exact outgoing link, and back
    # returns to that precise source card rather than the ordinary list.
    page.goto(BASE+'/craft?recipe=craftwoodencrate',wait_until='domcontentloaded',timeout=90000)
    card=page.locator('#recipe-craftwoodencrate')
    expect(page.locator('.craft-card')).to_have_count(1,timeout=30000)
    expect(card.locator('.craft-ingredients')).to_contain_text('8 досок')
    expect(card.locator('.craft-ingredients')).to_contain_text('16 гвоздей')
    expect(page.locator('#ingredient-region')).to_have_value('')
    card.get_by_role('link',name='Как изготовить: WoodenPlank',exact=True).click()
    exact_target(page,'craftwoodenplank','Изготовление досок','WoodenPlank')
    page.go_back(wait_until='domcontentloaded')
    expect(page).to_have_url(BASE+'/craft?recipe=craftwoodencrate')
    expect(page.locator('#recipe-craftwoodencrate')).to_be_visible()
    page.go_forward(wait_until='domcontentloaded')
    exact_target(page,'craftwoodenplank','Изготовление досок','WoodenPlank')
    page.reload(wait_until='domcontentloaded',timeout=90000)
    exact_target(page,'craftwoodenplank','Изготовление досок','WoodenPlank')
    if worker:page.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
    assert not any('/maps/data/' in u or '/craft-recipes.json' in u for u in req),req
    verify_state(page)
    assert not errors,errors

def run(p,w,h,worker=False):
    if worker:
        with tempfile.TemporaryDirectory(prefix='dayz-recipe-chain-') as profile:
            ctx=p.chromium.launch_persistent_context(profile,executable_path=EXE,args=ARGS,viewport={'width':w,'height':h})
            try:
                init(ctx);full_chain(ctx.pages[0],True)
            finally:ctx.close()
    else:
        b=p.chromium.launch(executable_path=EXE,args=ARGS,proxy=PROXY)
        ctx=b.new_context(viewport={'width':w,'height':h},service_workers='block',ignore_https_errors=bool(PROXY))
        try:
            init(ctx);full_chain(ctx.new_page())
        finally:b.close()
    print(f'{w}x{h} worker={worker}: all 3 same-tab exact recipe links, 18 CE links, filter/favorite/region persistence, direct/back/forward/reload, no private writes/prefetch/overflow',flush=True)
if __name__=='__main__':
    with sync_playwright() as p:
        for w,h in [(320,700),(390,844),(1440,900)]:run(p,w,h)
        if os.environ.get('DAYZ_SKIP_ACTIVE_WORKER')!='1' and not PROXY:
            for w,h in [(320,700),(390,844)]:run(p,w,h,True)
