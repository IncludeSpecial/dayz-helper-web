"""Opt-in real Chromium check against an already-running integrated build.
DAYZ_BASE_URL=http://127.0.0.1:3100 DAYZ_CHROMIUM=/tmp/chromium python scripts/browser-quick-search.py
Does not write production data; fresh browser contexts use synthetic local-only preferences.
"""
import os
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright, expect

BASE=os.environ.get("DAYZ_BASE_URL","http://127.0.0.1:3100").rstrip("/")
EXE=os.environ.get("DAYZ_CHROMIUM","/tmp/chromium")
URL=BASE+"/map?region=chernarus&mode=cartographic&x=13575&z=6480&zoom=0"
FULL="/maps/data/chernarus.json"
QUICK="/maps/data/chernarus-quick-search.json"

def fresh(browser,width,height):
    context=browser.new_context(viewport={"width":width,"height":height},service_workers="block")
    context.add_init_script('try { localStorage.setItem("dayz-map-layers:chernarus",JSON.stringify(["water"])); } catch {}')
    page=context.new_page()
    requests=[]
    errors=[]
    page.on("request",lambda req:requests.append(urlparse(req.url).path))
    page.on("pageerror",lambda err:errors.append(str(err)))
    page.goto(URL,wait_until="domcontentloaded")
    expect(page.locator(".coordinate-value")).to_contain_text("13575",timeout=30000)
    expect(page.locator(".coordinate-value")).to_contain_text("6480")
    expect(page.locator(".map-scale")).to_contain_text("1")
    return context,page,requests,errors

def open_search(page):
    page.get_by_role("button",name="Поиск на карте",exact=True).click()
    expect(page.get_by_role("button",name="Быстрый поиск",exact=True)).to_have_attribute("aria-pressed","true")
    return page.locator(".search-panel input[type=search]").first

def hit(page,kind,text):
    button=page.locator(f'[data-search-group="{kind}"] .marker-focus').first
    expect(button).to_contain_text(text,timeout=30000)
    return button

def no_overflow(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"), "horizontal overflow"

def normal(browser,width,height):
    context,page,requests,errors=fresh(browser,width,height)
    try:
        box=open_search(page)
        for q in ["Солнечный","Solnechny","Solnichniy"]:
            box.fill(q)
            hit(page,"area","X 13481.7 · Z 6116.1")
            expect(page.locator(".quick-result-groups section").first).to_have_attribute("data-search-group","area")
        box.fill("вода")
        hit(page,"water","X 13391.9 · Z 6276.5 · 274 м")
        hit(page,"water-infra","X 13295 · Z 6242.3 · 367 м")
        expect(page.locator(".quick-result-groups section").first).to_have_attribute("data-search-group","water")
        box.fill("топливо")
        hit(page,"fuel","X 13369.9 · Z 6611.6 · 244 м")
        assert requests.count(QUICK)==1,requests
        assert FULL not in requests,requests
        no_overflow(page)
        box.fill("Солнечный")
        target=hit(page,"area","X 13481.7 · Z 6116.1")
        before=page.evaluate("""Object.fromEntries(Object.entries(localStorage).filter(([k])=>k.startsWith('dayz-map-layers:')||k.startsWith('dayz-map-neutral-cartography')||k.startsWith('dayz-native-map-v2:')))""")
        target.click()
        expect(page.locator(".leaflet-popup-content")).to_contain_text("Ориентир группы спавна")
        after=page.evaluate("""Object.fromEntries(Object.entries(localStorage).filter(([k])=>k.startsWith('dayz-map-layers:')||k.startsWith('dayz-map-neutral-cartography')||k.startsWith('dayz-native-map-v2:')))""")
        assert before==after,(before,after)
        if width<880:
            page.get_by_role("button",name="Поиск на карте",exact=True).click()
        page.get_by_role("button",name="Все объекты",exact=True).click()
        box.fill("Train_Accident_Solnichniy")
        expect(page.locator(".search-panel .object-results button").first).to_contain_text("Поезд · Солнечный",timeout=30000)
        assert requests.count(FULL)==1,requests
        # Other regions retain the normal full search; old CH results cannot leak.
        if width<880:
            page.get_by_role("button",name="Закрыть панель карты").click()
        page.get_by_role("combobox",name="Регион",exact=True).select_option("livonia")
        if width<880:
            page.get_by_role("button",name="Поиск на карте",exact=True).click()
        expect(page.get_by_role("button",name="Быстрый поиск",exact=True)).to_have_attribute("aria-pressed","true")
        page.get_by_role("button",name="Все объекты",exact=True).click()
        box.fill("Водяная колонка")
        expect(page.locator(".search-panel .object-results button").first).to_contain_text("Водяная колонка",timeout=30000)
        assert "/maps/data/livonia.json" in requests
        if width<880:
            page.get_by_role("button",name="Закрыть панель карты").click()
        page.get_by_role("combobox",name="Регион",exact=True).select_option("chernarus")
        if width<880:
            page.get_by_role("button",name="Поиск на карте",exact=True).click()
        expect(page.get_by_role("button",name="Быстрый поиск",exact=True)).to_have_attribute("aria-pressed","true")
        expect(box).to_have_value("")
        assert not errors,errors
        print(f"{width}x{height}: grouped quick, one compact fetch, explicit full, focus/prefs, region switch pass")
    finally: context.close()

def compatibility(browser):
    context,page,requests,errors=fresh(browser,390,844)
    try:
        box=open_search(page);box.fill("вода")
        hit(page,"water","274 м");assert FULL not in requests
        page.get_by_role("button",name="Лут",exact=True).click()
        page.locator(".loot-panel input[type=search]").fill("BandageDressing")
        page.locator(".loot-panel .object-results button").filter(has_text="BandageDressing").first.click(timeout=30000)
        page.get_by_label("Уточнить по контейнерам и Tier").check(timeout=30000)
        expect(page.get_by_text("Совпали правила",exact=False)).to_be_visible(timeout=30000)
        assert requests.count(FULL)==1,requests
        assert not errors,errors
        print("Advanced loot after quick-only cold visit: full hash-checked compatibility pass")
    finally:context.close()

if __name__=="__main__":
    with sync_playwright() as p:
        args=["--no-sandbox","--disable-dev-shm-usage","--single-process","--no-zygote","--disable-gpu"]
        # Single-process Chromium may terminate after its last context closes.
        for w,h in [(320,700),(390,844),(1440,900)]:
            browser=p.chromium.launch(executable_path=EXE,args=args)
            try: normal(browser,w,h)
            finally: browser.close()
        browser=p.chromium.launch(executable_path=EXE,args=args)
        try: compatibility(browser)
        finally: browser.close()
