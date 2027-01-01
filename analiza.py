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
    g.keyboard.press("Escape"); R.clear()
    g.locator("main button:visible").filter(has_text="Ok").first.click(); g.wait_for_timeout(5000)
    print("TEXT", ascunde(g.locator("main").inner_text()[-700:]).replace("\n", " | "), g.locator("main .ant-picker input").evaluate_all("x=>x.map(e=>e.value)"))
    def sumar(x):
        rows = x if isinstance(x, list) else x.get("Data") or x.get("data") or x if isinstance(x, dict) else x
        return ascunde(json.dumps(rows)[:700])
    for z in range(13):
        for st, n, x in R:
            print("RASP", z, st, n, sumar(x))
            L = x.get("Data") if isinstance(x, dict) else x
            if isinstance(L, list) and L and isinstance(L[0], dict):
                o = {}
                for v in L:
                    t = next((str(v[k]) for k in v if re.search("time", k, re.I)), "")
                    h = (re.search(r"(\d\d):\d\d", t) or [0, "?"])[1]
                    for k, w in v.items():
                        try: o.setdefault(k, {}).setdefault(h, []).append(float(w))
                        except (ValueError, TypeError): pass
                print("SERII", z, len(L), json.dumps({k: {h: [round(sum(a) / len(a), 1), max(a)] for h, a in c.items() if max(a) > 0} for k, c in o.items()})[:3000])
        R.clear()
        pk = g.locator("main .ant-picker:visible")
        if not pk.count(): print("fara data"); break
        g.evaluate("""() => { const p=[...document.querySelectorAll('main .ant-picker')].filter(e=>e.offsetParent).at(-1); p.closest('.ant-space-item')?.previousElementSibling?.querySelector('.anticon-left')?.dispatchEvent(new MouseEvent('click',{bubbles:true})); }"""); g.wait_for_timeout(3500)
        print("DATA", g.locator("main .ant-picker:visible input").last.input_value())
