"""Analiza unica: radiatia pe panouri si puterea pe siruri. Doar citeste; nu scrie date."""
import json, os, re, urllib.request
from actualizare import LOGIN
from playwright.sync_api import sync_playwright
ascunde = lambda s: re.sub(r"[\w-]{12,}", "…", str(s))
with sync_playwright() as p:
    g = p.chromium.launch().new_context(locale="en-US", timezone_id="Europe/Bucharest", viewport={"width": 1400, "height": 1000}).new_page()
    g.set_default_timeout(60000); prins = []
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
    g.on("response", lambda r: r.request.resource_type in ("xhr", "fetch") and print("CERERE", r.status, ascunde(r.url.split("?")[0].split("/")[-1]), ascunde(r.text()[:300]) if r.status == 200 else ""))
    g.get_by_role("tab", name="Analysis").click(); g.wait_for_timeout(6000)
    print("TEXT", ascunde(g.locator("main").inner_text()[:2500]).replace("\n", " | "))
    print("CONTROALE", [ascunde(x) for x in g.locator("main .ant-select, main .ant-radio-button-wrapper, main .ant-checkbox-wrapper, main .ant-picker, main button").all_inner_texts()])
    for k in range(min(g.locator("main .ant-select:visible").count(), 3)):
        g.locator("main .ant-select:visible").nth(k).click(); g.wait_for_timeout(1000)
        print("OPTIUNI", k, [ascunde(x) for x in g.locator(".ant-select-item-option:visible, .ant-select-tree-title:visible").all_inner_texts()]); g.keyboard.press("Escape")
