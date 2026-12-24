# Panouri fotovoltaice

Pagină web cu producția, consumul, exportul, bateria și orele de soare, pe zile și pe luni.

- `index.html` este pagina, iar `date.json` conține datele ei.
- `.github/workflows/actualizare.yml` rulează zilnic la 10:00 (ora României): citește CloudInverter cu `actualizare.py` și `colector.js`, apoi salvează `date.json`.
- Contul și parola CloudInverter sunt secretele `CLOUDINVERTER_USER` și `CLOUDINVERTER_PASSWORD` din Settings → Secrets and variables → Actions. Nu se scriu niciodată în fișiere.
- Actualizare manuală: Actions → Actualizare zilnica → Run workflow.
