"""Analiza unica: radiatia pe panouri si puterea pe siruri. Doar citeste; nu scrie date."""
import json, os, re, urllib.request
from actualizare import LOGIN
from playwright.sync_api import sync_playwright
ascunde = lambda s: re.sub(r"[\w-]{12,}", "…", str(s))
with sync_playwright() as p:
    g = p.chromium.launch().new_context(locale="en-US", timezone_id="Europe/Bucharest", viewport={"width": 1400, "height": 1000}).new_page()
    g.set_default_timeout(20000); prins = []
    def pe(r):
        if "dayProductionAndConsumptionAreaTime" in r.url:
            try: prins.append(r.json())
            except Exception: prins.append({"eroare": r.status})
    g.on("response", pe)
    g.goto(LOGIN); g.get_by_label("Account").fill(os.environ["CLOUDINVERTER_USER"]); g.locator("input[type=password]").fill(os.environ["CLOUDINVERTER_PASSWORD"])
    g.locator("button[type=submit]").click(); g.locator("a[href*='#/group/detail/device']").first.click(); g.locator("a[href*='#/device/charts']").first.click()
    g.locator(".ant-picker input").first.wait_for(); g.wait_for_timeout(5000)
    print("FILE", [ascunde(x) for x in g.locator("[role=tab]").all_inner_texts()])
    g.get_by_role("tab", name="Information").click(); g.wait_for_timeout(4000)
    L = g.locator("main").inner_text().split("\n")
    for i, l in enumerate(L):
        if re.search(r"PV|string|MPPT|solar|rated|generat|producti", l, re.I): print("INFO", ascunde(" | ".join(L[i:i + 2])))
    R = []
    def q(r):
        if r.request.resource_type in ("xhr", "fetch"):
            try: R.append((r.status, ascunde(r.url.split("?")[0].split("/")[-1]), r.json() if r.status == 200 else None))
            except Exception: R.append((r.status, "?", None))
    g.on("response", q)
    g.get_by_role("tab", name="Analysis").click(); g.wait_for_timeout(5000)
    g.locator("main .ant-select:visible").first.click(); g.wait_for_timeout(800)
    g.locator(".ant-select-item-option:visible, .ant-select-tree-title:visible").get_by_text("PV", exact=True).first.click(); g.wait_for_timeout(1500)
    print("DUPA PV", [ascunde(x) for x in g.locator(".ant-select-item-option:visible, .ant-select-tree-title:visible, .ant-cascader-menu-item:visible").all_inner_texts()])
    g.keyboard.press("Escape")
    print("PICKER", ascunde(g.locator("main .ant-picker").evaluate_all("x=>x.map(e=>e.className+' '+e.querySelectorAll('input').length+' '+e.querySelector('input').placeholder+' ro='+e.querySelector('input').readOnly)")))
    def sumar(x):
        rows = x if isinstance(x, list) else x.get("Data") or x.get("data") or x if isinstance(x, dict) else x
        return ascunde(json.dumps(rows)[:700])
    g.get_by_role("tab", name="Logs").click(); g.wait_for_timeout(4000)
    c = g.locator("main .ant-picker:visible input")
    print("DATA inputuri", c.evaluate_all("x=>x.map(e=>e.placeholder+'='+e.value+' ro='+e.readOnly)"))
    def alege(z):
        for _ in range(4):
            t = g.locator(f".ant-picker-dropdown:visible td[title='{z}'].ant-picker-cell-in-view")
            if t.count(): t.first.click(); g.wait_for_timeout(500); return True
            g.locator(".ant-picker-dropdown:visible .ant-picker-header-prev-btn").first.click(); g.wait_for_timeout(400)
        return False
    for a, b in (("2026-12-20", "2026-12-26"), ("2026-12-13", "2026-12-19"), ("2026-12-06", "2026-12-12"), ("2026-12-01", "2026-12-05")):
        try:
            c.nth(0).click(); g.wait_for_timeout(800); ok = alege(a); ok2 = alege(b)
            g.locator("main button:visible").filter(has_text="Search").first.click(); g.wait_for_timeout(4000)
            print("DATA", a, b, ok, ok2, c.evaluate_all("x=>x.map(e=>e.value)"), g.locator("main .ant-pagination-total-text").all_inner_texts())
            for pag in range(5):
                for l in g.locator("main tbody tr:visible").all_inner_texts():
                    m = re.search(r"(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d).*?(Active|Inactive)\s+(.*)", l, re.S)
                    if m: print("LOGS", *m.groups())
                n = g.locator("main .ant-pagination-next:visible")
                if not n.count() or n.first.get_attribute("aria-disabled") == "true": break
                n.first.click(); g.wait_for_timeout(2000)
        except Exception as e:
            print("DATA eroare", a, type(e).__name__); g.keyboard.press("Escape")
