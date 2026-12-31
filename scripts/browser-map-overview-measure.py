"""Cold ordinary /map network and first POI insertion measurement.
DAYZ_BASE_URL=http://127.0.0.1:3100 DAYZ_CHROMIUM=/tmp/chromium python -u scripts/browser-map-overview-measure.py
Fresh browser contexts, cache disabled, service worker blocked. CDP 200KB/s down,
100KB/s up and 80ms added latency. Treat each navigation sample as variable;
compare same-origin runs and report encoded/decoded byte counts separately.
"""
import json,os
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
base=os.environ.get('DAYZ_BASE_URL','https://team.ne-nas.ru').rstrip('/')
proxy={'server':os.environ['HTTPS_PROXY']} if base.startswith('https') and 'HTTPS_PROXY' in os.environ else None
with sync_playwright() as p:
 for w,h in [(320,700),(390,844)]:
  for throttle in (False,True):
   browser=p.chromium.launch(executable_path=os.environ.get('DAYZ_CHROMIUM','/tmp/chromium'), args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'],proxy=proxy)
   context=browser.new_context(viewport={'width':w,'height':h},service_workers='block',ignore_https_errors=bool(proxy)); page=context.new_page(); cds=context.new_cdp_session(page)
   cds.send('Network.enable'); cds.send('Network.setCacheDisabled',{'cacheDisabled':True})
   if throttle:cds.send('Network.emulateNetworkConditions',{'offline':False,'latency':80,'downloadThroughput':200000,'uploadThroughput':100000,'connectionType':'cellular3g'})
   requests=[];errors=[];page.on('request',lambda r:requests.append(urlparse(r.url).path));page.on('pageerror',lambda e:errors.append(str(e)))
   try:
    page.add_init_script('''(()=>{new MutationObserver(()=>{if(!window.firstPoiAt&&document.querySelector('.dayz-poi-icon'))window.firstPoiAt=performance.now()}).observe(document,{subtree:true,childList:true})})()''')
    page.goto(base+'/map',wait_until='domcontentloaded',timeout=90000);page.locator('.dayz-poi-icon').first.wait_for(state='visible',timeout=90000)
    results=page.evaluate('''()=>({firstPoiMs:Math.round(window.firstPoiAt),poiVisible:document.querySelectorAll('.dayz-poi-icon').length,scale:document.querySelector('.map-scale')?.textContent?.trim(),resources:performance.getEntriesByType('resource').filter(r=>r.name.includes('/maps/data/chernarus.json')||r.name.includes('/maps/data/chernarus-overview-v1.json')).map(r=>({name:r.name,transfer:r.transferSize,encoded:r.encodedBodySize,decoded:r.decodedBodySize,start:Math.round(r.startTime),end:Math.round(r.responseEnd)}))})''')
    print(json.dumps({'w':w,'h':h,'throttle':throttle,**results,'errors':errors},ensure_ascii=False),flush=True)
   except Exception as e: print(json.dumps({'w':w,'h':h,'throttle':throttle,'error':str(e),'req':requests[-10:]}),flush=True)
   finally:context.close();browser.close()
