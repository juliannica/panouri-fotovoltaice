"""Analiza unica: radiatia pe panouri si puterea pe siruri. Doar citeste; nu scrie date."""
import json, os, re, urllib.request
from actualizare import LOGIN
B = "https://api.open-meteo.com/v1/forecast?latitude=45.95&longitude=27.1&timezone=Europe%2FBucharest&start_date=2026-12-04&end_date=2027-01-01&tilt=32&azimuth=45&hourly=global_tilted_irradiance,shortwave_radiation,direct_radiation,temperature_2m,snow_depth"
for m in ("", "&models=icon_eu", "&models=ecmwf_ifs025"):
    try:
        h = json.load(urllib.request.urlopen(B + m, timeout=60))["hourly"]
        z = {}
        for i, t in enumerate(h["time"]):
            d = z.setdefault(t[:10], [0, 0, 0, 0, 0, 0]); f = lambda k: h[k][i] or 0
            g = f("global_tilted_irradiance"); d[0] += g / 1000; d[1] += f("shortwave_radiation") / 1000; d[2] += f("direct_radiation") / 1000
            d[3] = max(d[3], f("snow_depth")); d[4] += g / 1000 * f("temperature_2m"); d[5] = max(d[5], g)
        print("METEO", m or "implicit", json.dumps({k: [round(x, 3) for x in v] for k, v in z.items()}))
    except Exception as e:
        print("METEO", m, "eroare", e)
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
    prins.clear(); g.get_by_role("tab", name="Chart", exact=True).click(); g.wait_for_timeout(5000)
    for _ in range(13):
        zi = g.locator(".ant-picker input").first.input_value(); r = prins[-1] if prins else {}
        D = r.get("Data") or []
        if D:
            if zi == "2027-01-01": print("CAMPURI", sorted(D[0]))
            c = [k for k in D[0] if re.search(r"pv|prod|solar|string", k, re.I)]
            o = {}
            for x in D:
                for k in c:
                    try: o.setdefault(k, {}).setdefault(x["inTime"][:2], []).append(float(x[k] or 0))
                    except (ValueError, TypeError): pass
            print("ZI", zi, len(D), {k: {h: [round(sum(v) / len(v), 2), max(v)] for h, v in q.items() if max(v) > 0} for k, q in o.items()})
        else: print("ZI", zi, "fara date", r.get("eroare"))
        prins.clear()
        g.evaluate("document.querySelector('.ant-picker').closest('.ant-space-item').previousElementSibling.querySelector('.anticon-left').dispatchEvent(new MouseEvent('click',{bubbles:true}))")
        g.wait_for_timeout(2500)
