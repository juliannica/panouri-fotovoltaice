// Ruleaza in pagina "Chart" a invertorului, din tabul deja autentificat. Doar citeste.
// Porneste in fundal; rezultatul ajunge in window.__cules. DE_LA = prima zi de recitit (AAAA-LL-ZZ).
window.__cules = {stare: 'lucrez'};
(async () => {
  const DE_LA = '__DE_LA__';
  const s = (ms) => new Promise((r) => setTimeout(r, ms));
  const prins = window.__prins = {};
  if (!window.__carlig) {
    window.__carlig = true;
    const nume = (u) => (/(monthProductionAndConsumptionArea|monthtwopiechartNew|dayProductionAndConsumptionAreaTime)(?:$|[?])/.exec(String(u)) || [])[1];
    const {open, send} = XMLHttpRequest.prototype;
    XMLHttpRequest.prototype.open = function (m, u) { this.__nume = nume(u); return open.apply(this, arguments); };
    XMLHttpRequest.prototype.send = function () {
      const n = this.__nume;
      if (n) {
        const t0 = Date.now();
        window.__jurnal = `${n}: cerere trimisa, fara raspuns inca`;
        this.addEventListener('loadend', () => {
          // jurnalul ajunge in logurile publice: doar starea si inceputul raspunsului, fara siruri lungi (token, serie)
          const text = typeof this.response === 'string' ? this.response : JSON.stringify(this.response);
          window.__jurnal = `${n}: stare ${this.status}, ${Date.now() - t0} ms, ${text?.length} caractere, ${JSON.stringify((text ?? '').slice(0, 160).replace(/[\w-]{12,}/g, '…'))}`;
          let corp = null;
          try { corp = typeof this.response === 'string' ? JSON.parse(this.response) : this.response; } catch {}
          (window.__prins[n] ||= []).push(corp); // null = CloudInverter a raspuns cu eroare
        });
      }
      return send.apply(this, arguments);
    };
  }
  const camp = () => document.querySelector('.ant-picker input')?.value;
  const inapoi = () => document.querySelector('.ant-picker').closest('.ant-space-item').previousElementSibling.querySelector('.anticon-left').dispatchEvent(new MouseEvent('click', {bubbles: true}));
  const mod = (t) => [...document.querySelectorAll('.ant-radio-button-wrapper')].find((e) => e.innerText.trim() === t).click();
  const fila = (t) => [...document.querySelectorAll('[role=tab]')].find((e) => e.innerText.trim() === t).click();
  // apasa, apoi asteapta raspunsurile noi declansate de acea apasare
  const dupa = async (apasa, nume) => {
    for (const n of nume) prins[n] = [];
    window.__jurnal = 'nicio cerere trimisa';
    apasa();
    for (let i = 0; i < 80; i++) { await s(300); if (nume.every((n) => prins[n]?.length)) { await s(300); return nume.map((n) => prins[n].at(-1)); } }
    throw new Error('fara raspuns: ' + nume.join(', ') + ' la ' + camp() + ' (' + window.__jurnal + ')');
  };
  const out = {luni: {}, zile: {}, lipsa: []};
  // informatii curente
  fila('Information'); await s(4000);
  const text = document.querySelector('main').innerText;
  const nr = (eticheta) => { const m = new RegExp(eticheta + '\\s+([\\d.]+)').exec(text); if (!m) throw new Error('lipseste ' + eticheta); return +m[1]; };
  out.citit_la = /Last Update\s+(\d{4}-\d\d-\d\d \d\d:\d\d)/.exec(text)[1];
  out.soc = nr('SOC'); out.capacitate_ah = nr('Battery capacity');
  out.total_incarcat = nr('Total Charge Energy'); out.total_descarcat = nr('Total Discharge Energy');
  out.azi_incarcat = nr('Daily Charge Energy'); out.azi_descarcat = nr('Daily Discharge Energy');
  // zile: graficul la 5 minute, de azi inapoi pana la DE_LA
  let [zi] = await dupa(() => fila('Chart'), ['dayProductionAndConsumptionAreaTime']);
  const azi = camp();
  for (;;) {
    const d = camp(), v = (zi?.Data || []).filter((x) => x.SOC !== null && x.SOC !== '');
    if (v.length) { const q = v.map((x) => +x.SOC); out.zile[d] = {soc_min: Math.min(...q), soc_max: Math.max(...q), soc_final: q.at(-1), ultima_citire: v.at(-1).inTime.slice(0, 5)}; }
    if (!zi?.Data) out.lipsa.push(`${d} (${window.__jurnal})`);
    if (d <= DE_LA) break;
    [zi] = await dupa(inapoi, ['dayProductionAndConsumptionAreaTime']);
    if (camp() >= d) throw new Error('data nu s-a schimbat de la ' + d);
  }
  // luni: energia pe zile si totalul, din luna curenta inapoi pana la luna lui DE_LA
  const L = ['monthProductionAndConsumptionArea', 'monthtwopiechartNew'];
  let [arie, total] = await dupa(() => mod('Month'), L);
  for (;;) {
    const luna = camp().slice(0, 7);
    if (arie?.Data && total) out.luni[luna] = {total: {productie: +total.Production, consum: +total.Consumption, export: +total.ToGrid, din_retea: +total.FromGrid, din_productie_proprie: +total.SelfProduction},
      zile: Object.fromEntries(arie.Data.map((z) => [luna + '-' + String(z.day).padStart(2, '0'), {productie: z.Production, consum: z.Consumption, export: z.powerToGrid, din_retea: z.powerFromGrid, incarcat: z.powerToBattery, descarcat: z.powerFromBattery}]))};
    else out.lipsa.push(`luna ${luna} (${window.__jurnal})`);
    if (luna <= DE_LA.slice(0, 7)) break;
    [arie, total] = await dupa(inapoi, L);
    if (camp().slice(0, 7) >= luna) throw new Error('luna nu s-a schimbat');
  }
  // pastreaza numai zilele cerute
  for (const l of Object.values(out.luni)) for (const d of Object.keys(l.zile)) if (d < DE_LA || d > azi) delete l.zile[d];
  window.__cules = {stare: 'gata', date: out};
})().catch((e) => { window.__cules = {stare: 'eroare', mesaj: String(e.message || e)}; });
'pornit'
