"""Regression: leave temporary shared layers, restore same-mode personal preset.
Fresh synthetic profiles, no real user data. Run after production build."""
import os,json
from urllib.parse import urlencode,urlparse,parse_qs
from playwright.sync_api import sync_playwright,expect
BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
ARGS=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']
NEUTRAL='dayz-map-neutral-cartography-v1'
SCHEMATIC='dayz-map-cartography-v1'
MARKS='dayz-native-map-v2:chernarus'
ROUTES='dayz-map-routes-v1:chernarus'
BASE_LAYERS='dayz-map-layers:chernarus'
SHARE='roads:raster-pilot,ce:rail,origins:ce,natural:sea'
def link(mode='cartographic',layers=None,x=13418,z=6357):
    query=dict(region='chernarus',mode=mode,x=x,z=z,zoom=0)
    if layers is not None:query['layers']=layers
    return BASE+'/map?'+urlencode(query)
def layers_panel(page):
    b=page.get_by_role('button',name='Слои и метки',exact=True)
    if b.get_attribute('aria-expanded')!='true':b.click()
def goto(page,url,x=13418):
    page.goto(url,wait_until='domcontentloaded')
    expect(page.locator('.coordinate-value')).to_contain_text(str(x),timeout=30000)
    expect(page.locator('.map-scale')).to_contain_text('1 м/px',timeout=30000)
def checked(page,id):return page.locator('input[value="'+id+'"]')
def preset(page):return page.get_by_role('button',name='Картографический набор',exact=True)
def saved(page):
    return page.evaluate("()=>Object.fromEntries(Object.keys(localStorage).filter(k=>k.startsWith('dayz-map-')||k.startsWith('dayz-native-map-')).sort().map(k=>[k,localStorage.getItem(k)]))")
def camera_state(page):
    # The coordinate strip may show the selected point, not Leaflet center.
    # The public camera-only share link serializes the actual getCenter/getZoom.
    page.get_by_role('button',name='Ссылка на карту',exact=True).click()
    field=page.locator('.share-box input')
    expect(field).to_be_visible(timeout=15000)
    params=parse_qs(urlparse(field.input_value()).query)
    page.locator('.share-box').get_by_role('button',name='Закрыть',exact=True).click()
    return {k:params[k][0] for k in ('region','mode','x','z','zoom')}
def exit_share(page,via_panel):
    if via_panel:
        layers_panel(page);page.locator('.cartography-panel').get_by_role('button',name='Мои слои').click()
    else:page.locator('.workspace-banner').get_by_role('button',name='Мои слои').click()
    expect(page.get_by_text('Временные слои из ссылки.')).to_have_count(0)
    layers_panel(page)
def seeded(page,values):page.evaluate("(v)=>Object.entries(v).forEach(([k,x])=>localStorage.setItem(k,x))",values)
def ready(page):
    layers_panel(page);expect(checked(page,'water')).to_be_visible(timeout=30000)
def custom(p,w,h):
    b=p.chromium.launch(executable_path=EXE,args=ARGS)
    try:
        c=b.new_context(viewport={'width':w,'height':h},service_workers='block');page=c.new_page();errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        goto(page,link());ready(page)
        expect(checked(page,'water')).to_be_checked();expect(checked(page,'fuel')).to_be_checked()
        checked(page,'fuel').uncheck()
        seeded(page,{MARKS:json.dumps({'extent':{'width':15360,'height':15360},'markers':[{'id':'qa','label':'QA','x':13410,'y':6320}]}),ROUTES:json.dumps({'routes':[{'id':'qa-route','name':'QA','points':[{'x':13410,'z':6320},{'x':13411,'z':6321}]}],'draft':{'id':None,'name':'','points':[]}}),SCHEMATIC:json.dumps({'enabled':True,'layers':['poi:fuel','natural:sea']})})
        own=page.evaluate('(key)=>localStorage.getItem(key)',NEUTRAL)
        assert own and 'poi:fuel' not in own
        for via_panel in [False,True]:
            goto(page,link(layers=SHARE))
            expect(page.locator('.leaflet-roadPilot-pane canvas')).to_be_visible(timeout=30000)
            ready(page);expect(checked(page,'water')).not_to_be_checked()
            expect(checked(page,'fuel')).not_to_be_checked()
            expect(page.get_by_role('checkbox',name='Ориентировочные дороги со снимка (пилот)')).to_be_checked()
            before=saved(page);camera=camera_state(page);scale=page.locator('.map-scale').inner_text()
            exit_share(page,via_panel)
            expect(preset(page)).to_have_attribute('aria-pressed','true')
            expect(checked(page,'water')).to_be_checked();expect(checked(page,'fuel')).not_to_be_checked()
            expect(page.get_by_role('checkbox',name='Ориентировочные дороги со снимка (пилот)')).not_to_be_checked()
            page.wait_for_function("""()=>{const c=document.querySelector('.leaflet-roadPilot-pane canvas');if(!c)return true;const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;for(let i=3;i<d.length;i+=4)if(d[i])return false;return true;}""",timeout=15000)
            expect(page.locator('.dayz-poi-icon[title="Водяная колонка"]')).to_be_visible(timeout=30000)
            after_camera=camera_state(page)
            assert all(after_camera[k]==camera[k] for k in ('region','mode','zoom'))
            assert all(abs(float(after_camera[k])-float(camera[k]))<=1 for k in ('x','z')),(camera,after_camera)
            layers_panel(page)
            assert page.locator('.map-scale').inner_text()==scale
            assert saved(page)==before,(saved(page),before)
        # Now explicitly disable the restored own preset in the same panel.
        page.locator('.cartography-panel').get_by_role('button',name='Мои слои').click()
        expect(preset(page)).to_have_attribute('aria-pressed','false')
        assert json.loads(page.evaluate('(key)=>localStorage.getItem(key)',NEUTRAL))['enabled'] is False
        # Separate independently saved schematic preset, explicit empty shared layer set.
        goto(page,link(mode='schematic',layers=''));ready(page)
        before=saved(page);exit_share(page,False)
        expect(preset(page)).to_have_attribute('aria-pressed','true')
        expect(checked(page,'fuel')).to_be_checked();expect(checked(page,'water')).not_to_be_checked()
        assert saved(page)==before
        assert not errors,errors
        print(f'{w}x{h}: both shared return controls, visible personal pump, disabled own preset, independent schematic, camera/storage unchanged')
    finally:b.close()
def edge(p,enabled):
    b=p.chromium.launch(executable_path=EXE,args=ARGS)
    try:
        c=b.new_context(viewport={'width':390,'height':844},service_workers='block');page=c.new_page()
        # Seed storage on same origin without allowing map auto-default first.
        page.goto(BASE+'/',wait_until='domcontentloaded')
        vals={BASE_LAYERS:'["water"]'}
        if enabled is not None:vals[NEUTRAL]=json.dumps({'enabled':enabled,'layers':[]})
        seeded(page,vals)
        goto(page,link(layers=''));ready(page);before=saved(page)
        exit_share(page,False)
        if enabled is False:
            expect(preset(page)).to_have_attribute('aria-pressed','false');expect(checked(page,'water')).to_be_checked()
        elif enabled is True:
            expect(preset(page)).to_have_attribute('aria-pressed','true');expect(checked(page,'water')).not_to_be_checked()
        else:
            expect(preset(page)).to_have_attribute('aria-pressed','true');expect(checked(page,'water')).to_be_checked()
        assert saved(page)==before,(saved(page),before)
        print(f'Blank shared link, saved empty/disabled/fresh preset case {enabled}: no storage mutation')
    finally:b.close()
if __name__=='__main__':
    with sync_playwright() as p:
        custom(p,320,700);custom(p,390,844)
        for enabled in (False,True,None):edge(p,enabled)
