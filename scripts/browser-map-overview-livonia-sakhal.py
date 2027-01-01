"""Fresh mobile profiles for Livonia and Sakhal overview #17. Only synthetic local data.

DAYZ_BASE_URL=http://127.0.0.1:3100 DAYZ_CHROMIUM=/tmp/chromium python -u scripts/browser-map-overview-livonia-sakhal.py
Optional DAYZ_REGIONAL_BASELINE=/tmp/dayz17 compares saved #16 live snapshots.
Use DAYZ_CAPTURE_REGIONAL_BASELINE=1 against the old deployment to record those files.
"""
import json,os,tempfile
from pathlib import Path
from urllib.parse import urlparse,parse_qs
from playwright.sync_api import sync_playwright,expect,Error
BASE=os.environ.get('DAYZ_BASE_URL','http://127.0.0.1:3100').rstrip('/')
EXE=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium')
ARGS=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']
PROXY={'server':os.environ['HTTPS_PROXY']} if BASE.startswith('https') and 'HTTPS_PROXY' in os.environ else None
MANIFEST='/maps/vector/manifest.json'
STATUS='point-overview-status'
REGIONS={
 'livonia':{'center':6400,'size':12800,'raw':41076,'counts':{320:{'direct':14,'switch':24},390:{'direct':14,'switch':28}},'focus':(2174,7461),'distant':(6082,4078)},
 'sakhal':{'center':7680,'size':15360,'raw':19644,'counts':{320:{'direct':14,'switch':14},390:{'direct':14,'switch':21}},'focus':(13915,11778),'distant':(5200,9957)},
}
def configure(region):
 global REGION,URL,OVERVIEW,FULL,SHARDS,PREF,MARKS,ROUTES,FIXTURE,CFG
 REGION=region;CFG=REGIONS[region]
 center=CFG['center'];size=CFG['size']
 URL=f'{BASE}/map?region={region}&mode=schematic&x={center}&z={center}&zoom=-6'
 OVERVIEW=f'/maps/data/{region}-overview-v1.json'
 FULL=f'/maps/data/{region}.json';SHARDS=f'/maps/vector/{region}/'
 PREF=f'dayz-map-layers:{region}';MARKS=f'dayz-native-map-v2:{region}';ROUTES=f'dayz-map-routes-v1:{region}'
 FIXTURE={
  MARKS:json.dumps({'extent':{'width':size,'height':size},'markers':[{'id':'qa-marker','label':'QA','x':5000,'y':5001}]}),
  ROUTES:json.dumps({'routes':[{'id':'qa-route','name':'QA','points':[{'x':5000,'z':5001},{'x':5020,'z':5001}]}],'draft':{'id':None,'name':'','points':[]}})
 }
def listen(page):
 req,err=[],[]
 page.on('request',lambda r:req.append(urlparse(r.url).path))
 page.on('pageerror',lambda e:err.append(str(e)))
 return req,err

def fresh(p,w=390,h=844,seed=None):
 b=p.chromium.launch(executable_path=EXE,args=ARGS,proxy=PROXY)
 c=b.new_context(viewport={'width':w,'height':h},service_workers='block',ignore_https_errors=bool(PROXY))
 if seed:c.add_init_script(seed)
 page=c.new_page();cd=c.new_cdp_session(page);cd.send('Network.enable');cd.send('Network.setCacheDisabled',{'cacheDisabled':True});req,err=listen(page)
 return b,page,req,err

def saved(page):
 return page.evaluate('keys=>Object.fromEntries(keys.map(k=>[k,localStorage.getItem(k)]))',[PREF,MARKS,ROUTES])

def layers(page):
 b=page.get_by_role('button',name='Слои и метки',exact=True)
 if b.get_attribute('aria-expanded')!='true':b.click()

def close(page):
 b=page.get_by_role('button',name='Закрыть панель карты')
 if b.is_visible():b.click()

def snapshot(page,coordinates=True):
 view=page.evaluate("""()=>({scale:document.querySelector('.map-scale')?.textContent?.trim(),coords:document.querySelector('.coordinate-value')?.textContent?.trim(),map:[document.querySelector('.native-map').clientWidth,document.querySelector('.native-map').clientHeight],icons:[...document.querySelectorAll('.dayz-poi-icon')].map(e=>[e.title||'',e.textContent||'',e.className,e.parentElement?.style.transform||'',e.style.transform||'']).map(x=>JSON.stringify(x)).sort()})""")
 if not coordinates:view.pop('coords')
 return view

def camera(page):
 page.get_by_role('button',name='Ссылка на карту',exact=True).click()
 field=page.locator('.share-box input');expect(field).to_be_visible(timeout=15000)
 url=field.input_value()
 assert 'layers=' not in url
 page.locator('.share-box').get_by_role('button',name='Закрыть',exact=True).click();close(page)
 params=parse_qs(urlparse(url).query)
 return url,{k:params[k][0] for k in ('region','mode','x','z','zoom')}

def cold(page,req,w,entry='direct',fallback=False,baseline=False):
 if entry=='direct':
  page.goto(URL,wait_until='domcontentloaded',timeout=90000)
  expect(page.locator('.coordinate-value')).to_contain_text(str(CFG['center']),timeout=90000)
 else:
  page.goto(BASE+'/map',wait_until='domcontentloaded',timeout=90000)
  expect(page.locator('.dayz-poi-icon')).to_have_count(33 if w==320 else 51,timeout=90000)
  page.get_by_role('combobox',name='Регион',exact=True).select_option(REGION)
 path=FULL if fallback or baseline else OVERVIEW
 page.wait_for_function("(path)=>performance.getEntriesByType('resource').some(r=>new URL(r.name).pathname===path)",arg=path,timeout=90000)
 expect(page.locator('.dayz-poi-icon')).to_have_count(CFG['counts'][w][entry],timeout=90000)
 expect(page.get_by_test_id(STATUS)).to_have_count(0 if fallback or baseline else 1)
 page.wait_for_timeout(1300)
 assert req.count(OVERVIEW)==int(not baseline) and req.count(FULL)==int(fallback or baseline),req
 return snapshot(page)

def measure_entries(p,w,h):
 for entry in ['direct','switch']:
  b,page,req,err=fresh(p,w,h)
  try:
   view=cold(page,req,w,entry)
   res=page.evaluate("(path)=>performance.getEntriesByType('resource').filter(r=>new URL(r.name).pathname===path).map(r=>({transfer:r.transferSize,encoded:r.encodedBodySize,decoded:r.decodedBodySize,start:r.startTime,end:r.responseEnd}))",OVERVIEW)
   assert res[0]['decoded']==CFG['raw'],(res,req)
   assert MANIFEST not in req and not err,(req,err)
   baseline=os.environ.get('DAYZ_REGIONAL_BASELINE')
   if baseline:assert view==json.loads(Path(f'{baseline}-{REGION}-baseline-{w}-{entry}.json').read_text()),(entry,w,view)
   print(f'{REGION} {w}x{h} {entry}: {len(view["icons"])} exact icon records, {view["scale"]}, {res}',flush=True)
  finally:b.close()
  # Full-file fallback with same camera gives equivalent real data and icon
  # order/position. Force only a malformed overview (no other assets).
  b,page,req,err=fresh(p,w,h)
  try:
   page.route('**'+OVERVIEW,lambda r:r.fulfill(status=200,content_type='application/json',body='{}'))
   assert cold(page,req,w,entry,fallback=True)==view
   assert not err,err
  finally:b.close()

def focus(page,x=None,z=None):
 if x is None:x,z=CFG['focus']
 page.get_by_role('button',name='Поиск на карте',exact=True).click()
 page.get_by_label('X / Z (м)',exact=True).fill(f'{x} {z}')
 page.get_by_role('button',name='Перейти',exact=True).click()
 expect(page.locator('.map-scale')).to_have_text('1 м/px',timeout=30000)
 expect(page.locator('.coordinate-value')).to_contain_text(str(x),timeout=30000)

def zoom_out(page):
 for _ in range(8):
  page.locator('.leaflet-control-zoom-out').click();page.wait_for_timeout(400)
 expect(page.locator('.map-scale')).to_have_text('16 м/px',timeout=10000)
 expect(page.get_by_test_id(STATUS)).to_have_count(1,timeout=30000)

def roundtrip(p,w,h,worker=False):
 b=None;profile=None
 if worker:
  profile=tempfile.TemporaryDirectory(prefix='dayz-regional-overview-')
  def start():return p.chromium.launch_persistent_context(profile.name, executable_path=EXE,args=ARGS,viewport={'width':w,'height':h},proxy=PROXY,ignore_https_errors=bool(PROXY))
  c=start();page=c.pages[0]
  page.goto(BASE+'/',wait_until='domcontentloaded')
  page.wait_for_function("async()=>{const r=await navigator.serviceWorker.ready;return r.active?.state==='activated'}",timeout=60000)
  page.wait_for_timeout(1000);page.reload(wait_until='domcontentloaded')
  page.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
  page.evaluate('o=>Object.entries(o).forEach(([k,v])=>localStorage.setItem(k,v))',FIXTURE)
  c.close();c=start();page=c.pages[0];req,err=listen(page)
 else:
  b,page,req,err=fresh(p,w,h)
  page.goto(BASE+'/',wait_until='domcontentloaded')
  page.evaluate('o=>Object.entries(o).forEach(([k,v])=>localStorage.setItem(k,v))',FIXTURE)
 try:
  cold(page,req,w)
  if worker:page.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
  before=saved(page)
  for _ in range(2):
   focus(page)
   expect(page.get_by_test_id(STATUS)).to_have_count(0,timeout=30000)
   assert MANIFEST in req and any(path.startswith(SHARDS) for path in req) and FULL not in req,req
   _,detail=camera(page)
   zoom_out(page);page.wait_for_timeout(400)
   assert req.count(OVERVIEW)==1 and FULL not in req and req.count(MANIFEST)==1,req
   url,center=camera(page)
   assert center['zoom']=='-4' and center['region']==REGION and center['mode']=='schematic'
   assert all(abs(float(center[k])-float(detail[k]))<=32 for k in ['x','z']), (center,detail)
   assert saved(page)==before
   if not worker:
    # Equivalent direct camera-only link must display identical basic point
    # composition; icon pixel placement may differ by Leaflet rounding.
    b2,other,req2,err2=fresh(p,w,h)
    try:
     other.goto(url,wait_until='domcontentloaded');expect(other.get_by_test_id(STATUS)).to_have_count(1,timeout=30000)
     expect(other.locator('.dayz-poi-icon').first).to_be_visible(timeout=30000);page.wait_for_timeout(500)
     def simple(pg):return sorted(tuple(json.loads(i)[:3]) for i in snapshot(pg)['icons'])
     assert simple(other)==simple(page),(simple(other),simple(page))
     assert req2.count(OVERVIEW)==1 and FULL not in req2 and not err2
    finally:b2.close()
  layers(page);page.locator('input[value="industrial"]').check()
  expect(page.get_by_test_id(STATUS)).to_have_count(0,timeout=30000)
  assert req.count(FULL)==1 and req.count(OVERVIEW)==1 and not err,(req,err)
  print(f'{REGION} {w}x{h} worker={worker}: two detail returns, restored overview/prefs/camera, explicit nonbasic escalation once',flush=True)
 finally:
  if worker:c.close();profile.cleanup()
  else:b.close()

def failure_and_escalation(p):
 # Exact full search and Tier/compatibility remain on the full index.
 for action in ['search','compatibility','retry']:
  b,page,req,err=fresh(p)
  try:
   cold(page,req,390)
   if action=='retry':
    page.route('**'+FULL,lambda r:r.abort());layers(page);page.locator('input[value="industrial"]').check()
    expect(page.get_by_test_id('point-overview-loading')).to_contain_text('Дополнительные объекты недоступны',timeout=30000)
    expect(page.get_by_test_id(STATUS)).to_have_count(1)
    page.unroute('**'+FULL);page.get_by_role('button',name='Повторить объекты').click()
   else:
    page.get_by_role('button',name='Поиск на карте',exact=True).click()
    if action=='search':
     page.get_by_role('button',name='Все объекты',exact=True).click()
     page.locator('.search-panel input[type=search]').first.fill('StaticHeliCrash')
     expect(page.locator('.search-panel .object-results button').first).to_contain_text('Крушение вертолёта',timeout=30000)
    else:
     page.get_by_role('button',name='Лут',exact=True).click()
     page.locator('.loot-panel input[type=search]').fill('BandageDressing')
     page.locator('.loot-panel .object-results button').filter(has_text='BandageDressing').first.click(timeout=30000)
     page.get_by_label('Уточнить по контейнерам и Tier').check(timeout=30000)
     expect(page.get_by_text('Совпали правила',exact=False)).to_be_visible(timeout=30000)
     assert f'/maps/data/{REGION}-compatibility.json' in req
   expect(page.get_by_test_id(STATUS)).to_have_count(0,timeout=30000)
   assert req.count(FULL)==(2 if action=='retry' else 1) and not err,(req,err)
   print(REGION+' '+action+' full-file path verified',flush=True)
  finally:b.close()
 # Saved explicit non-basic bypasses overview.
 b,page,req,err=fresh(p,seed=f"localStorage.setItem({PREF!r},JSON.stringify(['industrial']))")
 try:
  page.goto(URL,wait_until='domcontentloaded');expect(page.locator('.dayz-poi-icon').first).to_be_visible(timeout=30000)
  assert FULL in req and OVERVIEW not in req and not err
 finally:b.close()
 # Detailed-first link retains old shard-only path, without overview.
 b,page,req,err=fresh(p)
 try:
  x,z=CFG['focus'];page.goto(f'{BASE}/map?region={REGION}&mode=schematic&x={x}&z={z}&zoom=0',wait_until='domcontentloaded')
  expect(page.locator('.dayz-poi-icon').first).to_be_visible(timeout=30000)
  assert MANIFEST in req and any(path.startswith(SHARDS) for path in req) and OVERVIEW not in req and FULL not in req and not err
 finally:b.close()

def delayed(p):
 # Hold regional overview while switching to another supported region.
 b,page,req,err=fresh(p);held=[]
 try:
  page.route('**'+OVERVIEW,lambda r:held.append(r));page.goto(URL,wait_until='domcontentloaded')
  for _ in range(60):
   if held:break
   page.wait_for_timeout(100)
  assert held
  page.get_by_role('combobox',name='Регион',exact=True).select_option('nasdara')
  try:held[0].fulfill(status=200,content_type='application/json',path='public'+OVERVIEW)
  except Error:pass
  expect(page.locator('.dayz-poi-icon').first).to_be_visible(timeout=30000)
  expect(page.get_by_test_id(STATUS)).to_have_count(1)
  assert '/maps/data/nasdara-overview-v1.json' in req and '/maps/data/nasdara.json' not in req and FULL not in req and not err
 finally:b.close()
 # Hold uncached detail shards then zoom out and release responses: no stale
 # shard result or escalation can overwrite the retained regional overview.
 b,page,req,err=fresh(p);held=[]
 try:
  cold(page,req,390);focus(page)
  expect(page.get_by_test_id(STATUS)).to_have_count(0,timeout=30000)
  page.route('**'+SHARDS+'**',lambda route:held.append(route));focus(page,*CFG['distant'])
  for _ in range(60):
   if held:break
   page.wait_for_timeout(100)
  assert held,req
  zoom_out(page)
  for route in held:
   try:route.continue_()
   except Error:pass
  page.unroute('**'+SHARDS+'**');page.wait_for_timeout(1000)
  expect(page.get_by_test_id(STATUS)).to_have_count(1)
  assert req.count(OVERVIEW)==1 and FULL not in req and not err,(req,err)
 finally:b.close()
 print(REGION+' delayed region and detail responses retired',flush=True)

def failed_shards_and_tier(p):
 # Tier legend is complete in the subset, without full-file escalation.
 b,page,req,err=fresh(p)
 try:
  cold(page,req,390);layers(page)
  page.get_by_label('Зоны лута (Tier)',exact=True).check()
  source=json.loads(Path(f'public/maps/data/{REGION}.json').read_text())
  expect(page.locator('.tier-legend li')).to_have_count(len(source['tierOverlay']['legend']))
  assert page.locator('.tier-legend li').all_text_contents()==[tier['label'] for tier in source['tierOverlay']['legend']]
  close(page)
  # An actual failed detail shard still escalates with verified full bytes.
  page.route('**'+SHARDS+'**',lambda route:route.abort())
  focus(page)
  expect(page.get_by_test_id(STATUS)).to_have_count(0,timeout=30000)
  page.wait_for_function("(path)=>performance.getEntriesByType('resource').some(r=>new URL(r.name).pathname===path)",arg=FULL,timeout=30000)
  assert req.count(FULL)==1 and req.count(OVERVIEW)==1 and not err,(req,err)
  for _ in range(8):
   page.locator('.leaflet-control-zoom-out').click();page.wait_for_timeout(400)
  expect(page.get_by_test_id(STATUS)).to_have_count(0)
  assert req.count(FULL)==1 and req.count(OVERVIEW)==1
  print(REGION+' exact Tier legend and failed-shard full fallback',flush=True)
 finally:b.close()

def baseline_capture(p,w,h):
 for entry in ['direct','switch']:
  b,page,req,err=fresh(p,w,h)
  try:
   view=cold(page,req,w,entry,baseline=True)
   res=page.evaluate("(path)=>performance.getEntriesByType('resource').filter(r=>new URL(r.name).pathname===path).map(r=>({transfer:r.transferSize,encoded:r.encodedBodySize,decoded:r.decodedBodySize,start:r.startTime,end:r.responseEnd}))",FULL)
   assert not err
   prefix=os.environ.get('DAYZ_REGIONAL_BASELINE','/tmp/dayz17')
   Path(f'{prefix}-{REGION}-baseline-{w}-{entry}.json').write_text(json.dumps(view,ensure_ascii=False))
   print(REGION,w,h,entry,len(view['icons']),view['scale'],res,flush=True)
  finally:b.close()

if __name__=='__main__':
 with sync_playwright() as p:
  for region in REGIONS:
   if os.environ.get('DAYZ_OVERVIEW_REGION',region)!=region:continue
   configure(region)
   for w,h in [(320,700),(390,844)]:
    if os.environ.get('DAYZ_CAPTURE_REGIONAL_BASELINE')=='1':baseline_capture(p,w,h)
    else:measure_entries(p,w,h);roundtrip(p,w,h);roundtrip(p,w,h,worker=True)
   if os.environ.get('DAYZ_CAPTURE_REGIONAL_BASELINE')!='1':
    failure_and_escalation(p);delayed(p);failed_shards_and_tier(p)
