"""Opt-in Chromium QA on a prebuilt local site; no external test state."""
import os
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright, expect

BASE=os.environ.get("DAYZ_BASE_URL","http://127.0.0.1:3100").rstrip("/")
EXE=os.environ.get("DAYZ_CHROMIUM","/tmp/chromium")
PREFIX="/maps/data/usage-v1/"
ARGS=["--no-sandbox","--disable-dev-shm-usage","--disable-gpu"]
PREF="dayz-map-neutral-cartography-v1"
FREE_PREF="dayz-map-ce-usage-v1"

def layers(page):
    button=page.get_by_role("button",name="Слои и метки",exact=True)
    if button.get_attribute("aria-expanded")!="true":button.click()
    expect(button).to_have_attribute("aria-expanded","true")

def close_panel(page):
    button=page.get_by_role("button",name="Закрыть панель карты")
    if button.is_visible():button.click()

def go(page,x,z,extra=""):
    page.goto(f"{BASE}/map?region=chernarus&mode=cartographic&x={x}&z={z}&zoom=0{extra}",wait_until="domcontentloaded")
    expect(page.locator(".coordinate-value")).to_contain_text(str(round(x)),timeout=30000)
    expect(page.locator(".coordinate-value")).to_contain_text(str(round(z)))

def assert_mask(page,name):
    image=page.locator(".ce-usage-mask")
    expect(image).to_have_count(1,timeout=30000)
    expect(image).to_have_attribute("src",PREFIX+name.lower()+".png")
    page.wait_for_function("""()=>{const im=document.querySelector('.ce-usage-mask');return im?.complete&&im.naturalWidth===4096&&im.naturalHeight===4096}""",timeout=30000)
    expect(image).to_be_visible(timeout=30000)
    assert image.evaluate("(im)=>getComputedStyle(im).imageRendering")=="pixelated"
    assert image.evaluate("(im)=>getComputedStyle(im.parentElement).pointerEvents")=="none"

def source_pixel(page,x,z):
    return page.locator(".ce-usage-mask").evaluate("""(im,{x,z})=>{
       const canvas=document.createElement('canvas');canvas.width=1;canvas.height=1;
       const ctx=canvas.getContext('2d');const col=Math.floor(x/3.75),row=4095-Math.floor(z/3.75);
       ctx.drawImage(im,col,row,1,1,0,0,1,1);return Array.from(ctx.getImageData(0,0,1,1).data)
    }""",{"x":x,"z":z})

def check(p,w,h):
    browser=p.chromium.launch(executable_path=EXE,args=ARGS)
    context=browser.new_context(viewport={"width":w,"height":h},service_workers="block")
    page=context.new_page();requests=[];errors=[]
    page.on("request",lambda r:requests.append(urlparse(r.url).path))
    page.on("pageerror",lambda e:errors.append(str(e)))
    selection=page.get_by_role("combobox",name="Класс Usage CE")
    box=page.locator('[aria-label="Классификация Usage CE"]')
    try:
        # Ordinary fresh map: no Usage asset request until user selects class.
        go(page,12636,8792)
        layers(page)
        expect(selection).to_have_value("")
        assert not any(r.startswith(PREFIX) for r in requests)
        selection.select_option("usage:Industrial")
        expect(box).to_contain_text("Маска загружена",timeout=30000)
        assert_mask(page,"Industrial")
        assert source_pixel(page,12635.625,8791.875)==[139,67,185,255]
        assert source_pixel(page,13651.875,3373.125)[3]==0
        assert [r for r in requests if r.startswith(PREFIX)]==[PREFIX+"industrial.png"]
        before=page.evaluate("(keys)=>keys.map(k=>localStorage.getItem(k))",[PREF,FREE_PREF])
        assert before[0] is not None
        # Public URL override is isolated; exact independent overlap yields
        # both masks at the same cell when inspected separately.
        go(page,13652,3373,"&layers=usage%3ACoast")
        layers(page);expect(selection).to_have_value("usage:Coast")
        assert_mask(page,"Coast")
        assert source_pixel(page,13651.875,3373.125)==[139,67,185,255]
        selection.select_option("usage:Historical")
        assert_mask(page,"Historical")
        assert source_pixel(page,13651.875,3373.125)==[139,67,185,255]
        expect(box).to_contain_text("Маска загружена",timeout=30000)
        assert page.evaluate("(keys)=>keys.map(k=>localStorage.getItem(k))",[PREF,FREE_PREF])==before
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
        # A failed mask is a separate error and can be retried, no fallback to
        # the previous class. Off removes the image and does not fetch another.
        halted=PREFIX+"medic.png"
        page.route("**"+halted,lambda route:route.abort())
        selection.select_option("usage:Medic")
        expect(box).to_contain_text("Маска недоступна",timeout=30000)
        expect(page.locator(".ce-usage-mask")).to_have_attribute("src",halted)
        page.unroute("**"+halted)
        box.get_by_role("button",name="Повторить маску").click()
        assert_mask(page,"Medic")
        selection.select_option("")
        expect(page.locator(".ce-usage-mask")).to_have_count(0)
        assert page.evaluate("(keys)=>keys.map(k=>localStorage.getItem(k))",[PREF,FREE_PREF])==before
        # Region transition removes/hides all CH Usage and no other region
        # requests unsupported data.
        selection.select_option("usage:Coast")
        assert_mask(page,"Coast")
        close_panel(page)
        page.get_by_role("combobox",name="Регион",exact=True).select_option("livonia")
        layers(page)
        expect(box).to_have_count(0)
        expect(page.locator(".ce-usage-mask")).to_have_count(0)
        assert not errors,errors
        print(f"{w}×{h}: default off, exact source cell, independent overlap, shared override unchanged, retry and region clear")
    finally:browser.close()

if __name__=="__main__":
    with sync_playwright() as p:
        for w,h in [(320,700),(390,844),(1440,900)]:check(p,w,h)
