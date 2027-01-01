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
    R = []; P = []
    def cerere(r):
        if r.resource_type in ("xhr", "fetch"):
            P.append(ascunde(r.url.split("/")[-1])[:200] + " CORP " + ascunde(re.sub(r"(?i)(token|sn|serial|user|account|pass)[^&,]*", r"\1=…", r.post_data or ""))[:250])
    g.on("request", cerere)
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
    import datetime as dt
    for z in ["2027-01-01", "2026-12-31", "2026-12-30", "2026-12-29", "2026-12-21", "2026-12-20", "2026-12-15", "2026-12-14", "2026-12-13", "2026-12-09", "2026-12-08"]:
        R.clear(); P.clear(); n = g.locator("main .ant-picker:visible input").count()
        for k in range(n):
            c = g.locator("main .ant-picker:visible input").nth(k); c.click(); c.fill(z); c.press("Enter"); g.wait_for_timeout(500)
        g.locator("main button:visible").filter(has_text="Ok").first.click(); g.wait_for_timeout(4000)
        print("DATA", z, n, g.locator("main .ant-picker:visible input").evaluate_all("x=>x.map(e=>e.value)"), "raspunsuri", [(r[0]) for r in R], P)
        for st, n, x in R:
            L = x
            while isinstance(L, dict): L = next((v for v in L.values() if isinstance(v, (list, dict)) and v), [])
            for v in L:
                if z != "2027-01-01" and "07:00" <= v["inTime"] <= "17:00": print("RASP", v["inTime"][:5], *[v[f"mppt{m}{c}dc"] for m in (1, 2) for c in "VIP"])
    g.get_by_role("tab", name="Logs").click(); g.wait_for_timeout(5000)
    print("LOGS", ascunde(g.locator("main").inner_text()[:1800]).replace("\n", " | "))
    print("LOGS CONTROALE", [ascunde(x) for x in g.locator("main button:visible, main .ant-select:visible, main .ant-radio-button-wrapper:visible, main .ant-picker:visible").evaluate_all("x=>x.map(e=>e.className.slice(0,40)+':'+(e.innerText||e.querySelector('input')?.placeholder||''))")])
    print("MENIU", [ascunde(x) for x in g.locator("a:visible, [role=menuitem]:visible").all_inner_texts()])
