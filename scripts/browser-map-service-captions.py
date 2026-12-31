"""Opt-in mobile regression for collision-checked captions on real POIs.
No new geometry implied; fixed Solnichniy coordinates match map quality benchmark."""
import os
from urllib.parse import urlencode,urlparse
from playwright.sync_api import sync_playwright,expect
BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
ARGS=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']
GEOMETRY='roads:raster-pilot,ce:rail,origins:ce,natural:sea'
SERVICES=GEOMETRY+',labels:spawn,ref:reference,poi:water,poi:fuel'
def link(x,z,zoom,layers):
    return BASE+'/map?'+urlencode(dict(region='chernarus',mode='cartographic',x=x,z=z,zoom=zoom,layers=layers))
def inspect(page,expected):
    captions=page.locator('.context-service-caption')
    expect(captions).to_have_count(len(expected),timeout=30000)
    assert sorted(captions.all_text_contents())==sorted(expected)
    # Every caption fits inside the real map and avoids actual controls,
    # other labels and all visible POI icon boxes, not an assumed viewport.
    assert page.evaluate("""()=>{const m=document.querySelector('.native-map'),box=m.getBoundingClientRect();
      const labels=[...m.querySelectorAll('.context-place-label')],caps=[...m.querySelectorAll('.context-service-caption')];
      const obstacles=[...m.querySelectorAll('.leaflet-control,.dayz-poi-icon')];
      const overlap=(a,b)=>a.left<b.right&&a.right>b.left&&a.top<b.bottom&&a.bottom>b.top;
      return caps.every(el=>{const r=el.getBoundingClientRect();return r.left>=box.left&&r.right<=box.right&&r.top>=box.top&&r.bottom<=box.bottom&&
      [...obstacles,...labels.filter(l=>l!==el)].every(e=>!overlap(r,e.getBoundingClientRect()))});}"""),'caption collision'
def run(p,w,h):
    b=p.chromium.launch(executable_path=EXE,args=ARGS)
    try:
        ctx=b.new_context(viewport={'width':w,'height':h},service_workers='block');page=ctx.new_page()
        errors=[];paths=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:paths.append(urlparse(r.url).path))
        for x,z,zoom,selected,expected in [(13575,6480,0,GEOMETRY,[]),(13575,6480,0,SERVICES,[] if w==320 else ['Водяная колонка']),(13418,6357,0,SERVICES,['Водяная колонка']+(['Заправ. сооружение'] if w==390 else [])),(13418,6357,1,SERVICES,['Водяная колонка']),(13575,6480,-2.5,SERVICES,[])]:
            page.goto(link(x,z,zoom,selected),wait_until='domcontentloaded')
            expect(page.locator('.coordinate-value')).to_contain_text(str(x),timeout=30000)
            expect(page.locator('.leaflet-roadPilot-pane canvas')).to_be_visible(timeout=30000)
            if 'poi:water' in selected:
                # The narrow first view may have no visible candidate.
                page.get_by_role('button',name='Слои и метки',exact=True).click()
                expect(page.locator('input[value="water"]')).to_be_checked(timeout=30000)
                page.get_by_role('button',name='Закрыть панель карты').click()
            page.wait_for_timeout(600)
            inspect(page,expected)
            if x==13418 and zoom==0 and w==390:
                expect(page.locator('.context-reference-label')).to_contain_text('Solnicni')
                expect(page.locator('.context-spawn-label')).to_contain_text('Солнечный')
        # Turning off a source category immediately removes its caption.
        page.goto(link(13418,6357,1,SERVICES),wait_until='domcontentloaded')
        expect(page.locator('.context-service-caption')).to_contain_text('Водяная колонка',timeout=30000)
        page.get_by_role('button',name='Слои и метки',exact=True).click()
        page.locator('input[value="water"]').uncheck()
        inspect(page,[])
        assert '/maps/data/chernarus.json' not in paths,paths
        assert not errors,errors
        print(f'{w}x{h}: correct singleton captions, actual icon/label/control bounds, dense overview, hidden source, no full JSON')
    finally:b.close()
if __name__=='__main__':
    with sync_playwright() as p:run(p,320,700);run(p,390,844)
