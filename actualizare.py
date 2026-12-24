"""Citeste CloudInverter si orele de soare, apoi actualizeaza date.json.

Contul si parola vin numai din variabilele de mediu CLOUDINVERTER_USER si
CLOUDINVERTER_PASSWORD. Nu se scriu in fisiere si nu se afiseaza.
"""
import datetime as dt
import json
import os
import pathlib
import urllib.request

AICI = pathlib.Path(__file__).parent
DATE = AICI / "date.json"
LOGIN = "https://www.cloudinverter.net/dist/#/login/index"
SOARE = (
    "https://api.open-meteo.com/v1/forecast?latitude=45.95&longitude=27.1"
    "&daily=sunshine_duration&timezone=Europe%2FBucharest&start_date={}&end_date={}"
)


def citeste(de_la):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        pagina = browser.new_context(
            locale="en-US", timezone_id="Europe/Bucharest", viewport={"width": 1400, "height": 1000}
        ).new_page()
        pagina.set_default_timeout(60_000)
        pagina.goto(LOGIN)
        pagina.get_by_label("Account").fill(os.environ["CLOUDINVERTER_USER"])
        pagina.locator("input[type=password]").fill(os.environ["CLOUDINVERTER_PASSWORD"])
        pagina.locator("button[type=submit]").click()
        try:
            pagina.locator("a[href*='#/group/detail/device']").first.click()
        except Exception:
            raise SystemExit("Autentificarea in CloudInverter nu a reusit. Verifica secretele.") from None
        pagina.locator("a[href*='#/device/charts']").first.click()
        pagina.locator(".ant-picker input").wait_for()
        pagina.wait_for_timeout(5000)
        pagina.evaluate((AICI / "colector.js").read_text().replace("__DE_LA__", de_la))
        pagina.wait_for_function("window.__cules.stare !== 'lucrez'", timeout=600_000)
        cules = pagina.evaluate("window.__cules")
        browser.close()
    if cules["stare"] != "gata":
        raise SystemExit("Citirea nu a reusit: " + cules["mesaj"])
    return cules["date"]


def imbina(vechi, nou):
    """Adauga zilele si lunile citite peste cele pastrate."""
    zile = {**vechi.get("zile", {})}
    luni = {**vechi.get("luni", {})}
    for luna, continut in sorted(nou["luni"].items()):
        if not continut["zile"]:
            continue
        for zi, energie in continut["zile"].items():
            zile[zi] = {**zile.get(zi, {}), **energie, **nou["zile"][zi]}
        luni[luna] = {**luni.get(luna, {}), **continut["total"]}
    # Invertorul da doar contorul total al bateriei, asa ca luna curenta este
    # totalul minus lunile dinainte. O luna noua inchide luna precedenta.
    ordine = sorted(luni)
    azi = nou["citit_la"][:7]
    for camp in ("incarcat", "descarcat"):
        ramas = nou["total_" + camp]
        for luna in ordine[:-1]:
            if luna == ordine[-2] and "inchisa" not in luni[luna]:
                luni[luna][camp] = ramas - nou["azi_" + camp] if ordine[-1] == azi else ramas
            ramas -= luni[luna].get(camp, 0)
        if ordine:
            luni[ordine[-1]][camp] = ramas
    for luna in ordine[:-1]:
        luni[luna]["inchisa"] = True
    return {
        "citit_la": nou["citit_la"],
        "soc": nou["soc"],
        "capacitate_ah": nou["capacitate_ah"],
        "luni": luni,
        "zile": dict(sorted(zile.items())),
    }


def adauga_soare(date, de_la):
    ultima = max(date["zile"])
    # Open-Meteo pastreaza cam trei luni, deci completam si zilele mai vechi ratate.
    limita = (dt.date.fromisoformat(ultima) - dt.timedelta(days=85)).isoformat()
    lipsa = [zi for zi, v in date["zile"].items() if zi >= limita and v.get("ore_soare") is None]
    de_la = min([de_la, *lipsa])
    try:
        with urllib.request.urlopen(SOARE.format(de_la, ultima), timeout=30) as r:
            zilnic = json.load(r)["daily"]
    except Exception as e:
        print("Orele de soare lipsesc acum, pagina le cere singura:", e)
        return
    for zi, secunde in zip(zilnic["time"], zilnic["sunshine_duration"]):
        if zi in date["zile"] and secunde is not None:
            date["zile"][zi]["ore_soare"] = round(secunde / 3600, 1)


def main():
    vechi = json.loads(DATE.read_text())
    # Recitim si ultimele doua zile pastrate, pentru ca ultima era incompleta.
    de_la = (dt.date.fromisoformat(max(vechi["zile"])) - dt.timedelta(days=1)).isoformat()
    date = imbina(vechi, citeste(de_la))
    adauga_soare(date, de_la)
    DATE.write_text(json.dumps(date, ensure_ascii=False, indent=1) + "\n")
    print("Actualizat pana la", date["citit_la"])


if __name__ == "__main__":
    main()
