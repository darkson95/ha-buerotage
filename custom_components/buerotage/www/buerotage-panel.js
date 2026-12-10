// Panel Bürotage: Jahrestabelle und Ausnahmen von der Standard-Quote. Plain Web Component, kein Build-Schritt.

const MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"];
const STATUS = {
  ok: { klasse: "ok", text: "erfüllt" },
  tol: { klasse: "tol", text: "toleriert" },
  unter: { klasse: "unter", text: "unterschritten" },
};
// kern: auch in der Übersicht; kurz: Kopf auf schmalen Bildschirmen
const SPALTEN = [
  { k: "werktage", text: "Werktage" },
  { k: "urlaub", text: "Urlaub" },
  { k: "krank", text: "Krank" },
  { k: "arbeitstage", text: "Arbeitstage", kurz: "Arb.", kern: true },
  { k: "buero", text: "Büro" },
  { k: "dienstreise", text: "Dienstreise", titel: "Präfixe für Dienstreisen, zählen als Bürotag" },
  { k: "buerotage", text: "Bürotage", kurz: "Büro", kern: true, titel: "Büro + Dienstreise" },
  { k: "mindest", text: "Mindest", kurz: "Min.", kern: true },
  { k: "differenz", text: "Differenz", kurz: "Diff.", kern: true },
  { k: "soll", text: "Soll" },
  { k: "ist", text: "Ist", kern: true },
  { k: "woche", text: "Ø Tage/Woche", kurz: "Ø/Wo", titel: "Bürotage pro Arbeitswoche im Schnitt des Monats" },
];
const zahl = (v, st = 1) => (v === null || v === undefined ? "–" : Number(v).toLocaleString("de-DE", { maximumFractionDigits: st }));
// Bürotage pro Arbeitswoche im Schnitt: Quote × Arbeitstage pro Woche
const proWoche = (buero, arbeit, woche) => (arbeit > 0 ? zahl((buero / arbeit) * woche) : "–");
const vz = (v) => (v > 0 ? "+" : "") + zahl(v);
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
// Auf 0,1 runden, damit 8,4 − 8,4 nicht an Gleitkomma-Resten scheitert.
const r1 = (v) => Math.round(v * 10) / 10;

function status(buero, mindest, toleriert) {
  if (mindest === null) return null;
  if (r1(buero) >= r1(mindest)) return STATUS.ok;
  return r1(buero) >= r1(toleriert) ? STATUS.tol : STATUS.unter;
}

class BuerotagePanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._jahr = new Date().getFullYear();
    this._daten = null;
    this._ausnahmen = [];
    this._fehler = "";
    this._details = false;
    this._ausnahmenOffen = false;
  }

  set hass(hass) {
    const erstes = !this._hass;
    this._hass = hass;
    if (this._menu) this._menu.hass = hass;
    if (erstes) {
      this._rahmen();
      this._laden();
    }
  }

  set narrow(n) {
    this._narrow = n;
    if (this._menu) this._menu.narrow = n;
  }

  _rahmen() {
    this.shadowRoot.innerHTML = `
      <style>
        :host { display: block; background: var(--primary-background-color); min-height: 100vh; color: var(--primary-text-color);
                --ok: var(--success-color, #43a047); --tol: var(--warning-color, #ffa600); --unter: var(--error-color, #db4437); }
        .kopf { display: flex; align-items: center; height: var(--header-height, 56px); padding: 0 8px;
                background: var(--app-header-background-color); color: var(--app-header-text-color); font-size: 20px; }
        .kopf .titel { margin-left: 8px; }
        main { padding: 16px; display: grid; gap: 16px; }
        ha-card { padding: 16px 20px; display: block; }
        .leiste { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px 16px; margin-bottom: 12px; }
        .jahr { display: flex; align-items: center; gap: 12px; font-size: 24px; font-weight: 500; }
        .ansicht { display: inline-flex; border: 1px solid var(--divider-color); border-radius: 20px; overflow: hidden; }
        .ansicht button { border: none; border-radius: 0; padding: 6px 14px; color: var(--secondary-text-color); }
        .ansicht button.an { background: color-mix(in srgb, var(--primary-color) 18%, transparent); color: var(--primary-color); }
        .stand { display: flex; align-items: center; gap: 12px; color: var(--secondary-text-color); font-size: 14px; }
        button:disabled { opacity: .6; cursor: default; }
        .legende { display: flex; gap: 20px; flex-wrap: wrap; color: var(--secondary-text-color); font-size: 14px; }
        .legende span { display: inline-flex; align-items: center; gap: 6px; }
        .punkt { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }
        .punkt.ok { background: var(--ok); } .punkt.tol { background: var(--tol); } .punkt.unter { background: var(--unter); }
        .rahmen { overflow-x: auto; }
        table { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 15px; font-variant-numeric: tabular-nums; }
        th { padding: 8px 12px; text-align: right; font-size: 12px; font-weight: 500; text-transform: uppercase; letter-spacing: .06em;
             color: var(--secondary-text-color); border-bottom: 1px solid var(--divider-color); white-space: nowrap; }
        td { padding: 8px 12px; text-align: right; border-bottom: 1px solid var(--divider-color); white-space: nowrap; }
        th:first-child, td:first-child { text-align: left; }
        td:first-child { font-weight: 500; border-left: 4px solid transparent; }
        tbody tr:hover td { background: var(--secondary-background-color); }
        tr.ok td:first-child { border-left-color: var(--ok); }
        tr.tol td { background: color-mix(in srgb, var(--tol) 10%, transparent); }
        tr.tol td:first-child { border-left-color: var(--tol); }
        tr.unter td { background: color-mix(in srgb, var(--unter) 12%, transparent); }
        tr.unter td:first-child { border-left-color: var(--unter); }
        .jetzt { margin-left: 8px; font-size: 11px; font-weight: 500; padding: 2px 8px; border-radius: 10px; vertical-align: middle;
                 background: var(--primary-color); color: var(--text-primary-color); }
        .chip { display: inline-block; min-width: 4.5em; text-align: center; padding: 3px 10px; border-radius: 12px; font-weight: 500; }
        .chip.ok { color: var(--ok); background: color-mix(in srgb, var(--ok) 15%, transparent); }
        .chip.tol { color: var(--tol); background: color-mix(in srgb, var(--tol) 18%, transparent); }
        .chip.unter { color: var(--unter); background: color-mix(in srgb, var(--unter) 18%, transparent); }
        td.fett { font-weight: 600; }
        tr.summe td { font-weight: 600; font-size: 16px; border-top: 2px solid var(--divider-color); border-bottom: none; padding-top: 12px; }
        h2 { margin: 0; font-size: 18px; font-weight: 500; display: inline; }
        summary { cursor: pointer; padding: 4px 0; }
        .anzahl { margin-left: 6px; font-size: 13px; padding: 1px 8px; border-radius: 10px; vertical-align: middle;
                  background: var(--secondary-background-color); color: var(--secondary-text-color); }
        .hinweis { color: var(--secondary-text-color); font-size: 14px; margin: 12px 0 16px; }
        .ausnahme { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; padding: 12px 16px; margin-bottom: 8px;
                    border-radius: 12px; background: var(--secondary-background-color); }
        .ausnahme label { color: var(--secondary-text-color); font-size: 14px; }
        input { font: inherit; padding: 8px 12px; background: var(--card-background-color); color: inherit;
                border: 1px solid var(--divider-color); border-radius: 8px; color-scheme: light dark; }
        input:focus { outline: 2px solid var(--primary-color); outline-offset: -1px; }
        input[type=number] { width: 5em; }
        button { font: inherit; font-weight: 500; cursor: pointer; padding: 8px 16px; border-radius: 20px; border: 1px solid var(--divider-color);
                 background: transparent; color: var(--primary-color); }
        button:hover { background: color-mix(in srgb, var(--primary-color) 10%, transparent); }
        button.primaer { background: var(--primary-color); color: var(--text-primary-color); border-color: var(--primary-color); }
        button.rund { width: 40px; height: 40px; padding: 0; border-radius: 50%; color: var(--primary-text-color); font-size: 20px; }
        button.weg { margin-left: auto; border: none; color: var(--secondary-text-color); padding: 8px 12px; }
        .aktionen { display: flex; gap: 12px; margin-top: 16px; }
        .fehler { color: var(--unter); margin: 8px 0; }
        .kurz, .karten { display: none; }
        .karte { padding: 10px 12px; border-radius: 12px; border-left: 4px solid transparent; background: var(--secondary-background-color); }
        .karte.ok { border-left-color: var(--ok); } .karte.tol { border-left-color: var(--tol); } .karte.unter { border-left-color: var(--unter); }
        .karte-kopf { display: flex; justify-content: space-between; align-items: center; font-weight: 500; margin-bottom: 8px; }
        .karte .kurz { display: none; } .karte .lang { display: inline; }
        dl { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px 12px; margin: 0; font-variant-numeric: tabular-nums; }
        dt { font-size: 11px; text-transform: uppercase; letter-spacing: .04em; color: var(--secondary-text-color); }
        dd { margin: 0; font-size: 15px; }
        @media (max-width: 700px) {
          main { padding: 8px; gap: 8px; }
          ha-card { padding: 12px; }
          .lang { display: none; } .kurz { display: inline; }
          table { font-size: 14px; }
          th, td { padding: 8px 6px; }
          th { letter-spacing: 0; }
          tr.summe td { font-size: 14px; }
          .chip { min-width: 3em; padding: 2px 6px; }
          .rahmen.details { display: none; }
          .karten { display: grid; gap: 8px; }
          .ausnahme { padding: 10px; }
        }
      </style>
      <div class="kopf"><ha-menu-button></ha-menu-button><span class="titel">Bürotage</span></div>
      <main id="inhalt"></main>`;
    this._menu = this.shadowRoot.querySelector("ha-menu-button");
    this._menu.hass = this._hass;
    this._menu.narrow = this._narrow;
  }

  async _laden() {
    this._fehler = "";
    try {
      this._daten = await this._hass.callWS({ type: "buerotage/year", year: this._jahr });
      this._ausnahmen = this._daten.ausnahmen.map((a) => ({ ...a }));
    } catch (e) {
      this._daten = null;
      this._fehler = e.message || String(e);
    }
    this._zeichnen();
  }

  async _speichern() {
    this._fehler = "";
    try {
      await this._hass.callWS({ type: "buerotage/ausnahmen/set", ausnahmen: this._ausnahmen.filter((a) => a.von && a.bis) });
      await this._laden();
    } catch (e) {
      this._fehler = e.message || String(e);
      this._zeichnen();
    }
  }

  async _neuBerechnen() {
    this._rechnet = true;
    this._zeichnen();
    let fehler = "";
    try {
      await this._hass.callWS({ type: "buerotage/refresh" });
    } catch (e) {
      fehler = e.message || String(e);
    }
    this._rechnet = false;
    await this._laden();
    // _laden setzt den Fehler zurück; ein Fehler beim Neuberechnen soll sichtbar bleiben
    if (fehler) { this._fehler = fehler; this._zeichnen(); }
  }

  // Zeilen einmal berechnen, dann als Tabelle (Übersicht/Details) und als Monatskarten (Details, schmaler Bildschirm) zeichnen
  _zeilen() {
    const d = this._daten;
    const jetzt = new Date();
    // Toleranz in Tagen pro Arbeitswoche als Prozentpunkte: bei 5 Tagen 0,5 Tage = 10 pp (60 % → 50 %)
    const woche = d.wochentage || 5;
    const tolPP = (d.toleranz * 100) / woche;
    const summe = { werktage: 0, urlaub: 0, krank: 0, arbeitstage: 0, buero: 0, dienstreise: 0, buerotage: 0, mindest: 0, toleriert: 0, mindestOk: true };
    const chip = (diff, st) => (diff === null ? "–" : `<span class="chip ${st.klasse}">${vz(diff)}</span>`);
    const zeilen = d.monate.map((m, i) => {
      const toleriert = m.quote_soll === null ? null : (m.arbeitstage * Math.max(m.quote_soll - tolPP, 0)) / 100;
      for (const k of ["werktage", "urlaub", "krank", "buero", "dienstreise", "arbeitstage", "buerotage"]) summe[k] += m[k];
      if (m.mindest_buerotage === null) summe.mindestOk = false;
      else { summe.mindest += m.mindest_buerotage; summe.toleriert += toleriert; }
      // Status je Monat kommt aus calc.py (wie der Sensor), nur die Jahreszeile rechnet hier
      const st = STATUS[{ erfuellt: "ok", toleriert: "tol", unterschritten: "unter" }[m.status]] || null;
      const diff = m.mindest_buerotage === null ? null : m.buerotage - m.mindest_buerotage;
      const aktuell = d.jahr === jetzt.getFullYear() && i === jetzt.getMonth();
      return {
        name: `<span class="lang">${MONATE[i]}</span><span class="kurz">${MONATE[i].slice(0, 3)}</span>${aktuell ? `<span class="jetzt">läuft</span>` : ""}`,
        st,
        w: {
          werktage: zahl(m.werktage), urlaub: zahl(m.urlaub), krank: zahl(m.krank), arbeitstage: zahl(m.arbeitstage),
          buero: zahl(m.buero), dienstreise: zahl(m.dienstreise), buerotage: zahl(m.buerotage), mindest: zahl(m.mindest_buerotage),
          differenz: chip(diff, st), soll: m.quote_soll === null ? "–" : zahl(m.quote_soll) + " %", ist: `${zahl(m.quote_ist)} %`,
          woche: proWoche(m.buerotage, m.arbeitstage, woche),
        },
      };
    });
    const quoteJahr = summe.arbeitstage > 0 ? (summe.buerotage / summe.arbeitstage) * 100 : 0;
    const stJahr = summe.mindestOk ? status(summe.buerotage, summe.mindest, summe.toleriert) : null;
    zeilen.push({
      name: "Jahr", st: null, summe: true,
      w: {
        werktage: zahl(summe.werktage), urlaub: zahl(summe.urlaub), krank: zahl(summe.krank), arbeitstage: zahl(summe.arbeitstage),
        buero: zahl(summe.buero), dienstreise: zahl(summe.dienstreise), buerotage: zahl(summe.buerotage),
        mindest: summe.mindestOk ? zahl(summe.mindest) : "–", differenz: chip(summe.mindestOk ? summe.buerotage - summe.mindest : null, stJahr),
        soll: "", ist: `${zahl(quoteJahr)} %`, woche: proWoche(summe.buerotage, summe.arbeitstage, woche),
      },
    });
    return zeilen;
  }

  _tabelle(zeilen) {
    const spalten = SPALTEN.filter((s) => this._details || s.kern);
    const kopf = spalten.map((s) => `<th${s.titel ? ` title="${s.titel}"` : ""}><span class="lang">${s.text}</span><span class="kurz">${s.kurz || s.text}</span></th>`).join("");
    const reihen = zeilen.map((z) => `<tr class="${z.summe ? "summe" : z.st ? z.st.klasse : ""}" title="${z.st ? z.st.text : ""}">
        <td>${z.name}</td>${spalten.map((s) => `<td${s.k === "buerotage" ? ' class="fett"' : ""}>${z.w[s.k]}</td>`).join("")}</tr>`);
    return `<div class="rahmen${this._details ? " details" : ""}"><table>
      <thead><tr><th>Monat</th>${kopf}</tr></thead>
      <tbody>${reihen.join("")}</tbody></table></div>`;
  }

  // Details auf schmalen Bildschirmen: eine Karte je Monat statt 13 Spalten
  _karten(zeilen) {
    return `<div class="karten">${zeilen.map((z) => `<div class="karte ${z.summe ? "summe" : z.st ? z.st.klasse : ""}">
        <div class="karte-kopf"><span>${z.name}</span>${z.w.differenz}</div>
        <dl>${SPALTEN.filter((s) => s.k !== "differenz" && z.w[s.k] !== "").map((s) => `<div><dt>${s.text}</dt><dd>${z.w[s.k]}</dd></div>`).join("")}</dl>
      </div>`).join("")}</div>`;
  }

  // Planungshilfe nur für den laufenden Monat: vergangene sind ganz geleistet, künftige ganz geplant
  _planung() {
    const jetzt = new Date();
    const m = this._daten.jahr === jetzt.getFullYear() && this._daten.monate[jetzt.getMonth()];
    if (!m) return "";
    const rest = m.fehlend > 0
      ? `Noch <b>${m.fehlend}</b> Bürotage nötig, ${m.frei} freie Werktage übrig${m.fehlend > m.frei ? " – nicht mehr erreichbar" : ""}.`
      : "Mindest-Bürotage erreicht.";
    return `<p class="hinweis planung">${MONATE[jetzt.getMonth()]}: ${m.geleistet} Bürotage geleistet, ${m.geplant} geplant. ${rest}</p>`;
  }

  _inhalt() {
    const zeilen = this._zeilen();
    return this._planung() + this._tabelle(zeilen) + (this._details ? this._karten(zeilen) : "");
  }

  _ausnahmenEditor() {
    const zeilen = this._ausnahmen
      .map((a, i) => `<div class="ausnahme">
        <label>von</label><input type="month" data-i="${i}" data-f="von" value="${esc(a.von)}">
        <label>bis</label><input type="month" data-i="${i}" data-f="bis" value="${esc(a.bis)}">
        <input type="number" min="0" max="100" step="1" data-i="${i}" data-f="quote" value="${esc(a.quote)}"> <label>%</label>
        <button class="weg" data-weg="${i}" title="Entfernen">✕</button></div>`)
      .join("");
    const standard = this._daten ? `${zahl(this._daten.standard)} %` : "der Standard";
    // Gespeicherte Anzahl im Titel, nicht die ungespeicherten Zeilen im Editor
    const anzahl = this._daten ? this._daten.ausnahmen.length : this._ausnahmen.length;
    return `<details id="ausnahmen" ${this._ausnahmenOffen ? "open" : ""}>
      <summary><h2>Ausnahmen von der Soll-Quote <span class="anzahl">${anzahl}</span></h2></summary>
      <p class="hinweis">Jeder Monat ohne Ausnahme hat ${standard} (Standard, änderbar im Options-Dialog der Integration). Eine Ausnahme gilt von bis einschließlich bis.</p>
      ${zeilen}
      <div class="aktionen"><button id="neu">+ Ausnahme hinzufügen</button><button class="primaer" id="speichern">Speichern</button></div>
    </details>`;
  }

  _zeichnen() {
    const inhalt = this.shadowRoot.getElementById("inhalt");
    inhalt.innerHTML = `
      <ha-card>
        <div class="leiste">
          <div class="jahr"><button class="rund" id="zurueck" title="Vorjahr">‹</button><span>${this._jahr}</span><button class="rund" id="vor" title="Folgejahr">›</button></div>
          <div class="ansicht"><button id="uebersicht" class="${this._details ? "" : "an"}">Übersicht</button><button id="details" class="${this._details ? "an" : ""}">Details</button></div>
          <div class="stand">
            ${this._daten ? `<span>Berechnet ${new Date(this._daten.berechnet).toLocaleString("de-DE", { dateStyle: "medium", timeStyle: "short" })}</span>` : ""}
            <button id="rechnen" ${this._rechnet ? "disabled" : ""}>${this._rechnet ? "Rechnet …" : "↻ Neu berechnen"}</button>
          </div>
          <div class="legende">
            <span><i class="punkt ok"></i>erfüllt</span>
            <span><i class="punkt tol"></i>toleriert${this._daten ? ` (bis ${zahl(this._daten.toleranz)} Tage pro Woche unter Soll)` : ""}</span>
            <span><i class="punkt unter"></i>unterschritten</span>
          </div>
        </div>
        ${this._fehler ? `<div class="fehler">${esc(this._fehler)}</div>` : ""}
        ${this._daten ? this._inhalt() : this._fehler ? "" : "Lädt …"}
      </ha-card>
      <ha-card>${this._ausnahmenEditor()}</ha-card>`;
    inhalt.querySelector("#zurueck").onclick = () => { this._jahr--; this._laden(); };
    inhalt.querySelector("#vor").onclick = () => { this._jahr++; this._laden(); };
    inhalt.querySelector("#neu").onclick = () => {
      const jetzt = new Date();
      const monat = `${jetzt.getFullYear()}-${String(jetzt.getMonth() + 1).padStart(2, "0")}`;
      this._ausnahmen.push({ von: monat, bis: monat, quote: this._daten ? this._daten.standard : 60 });
      this._zeichnen();
    };
    inhalt.querySelector("#uebersicht").onclick = () => { this._details = false; this._zeichnen(); };
    inhalt.querySelector("#details").onclick = () => { this._details = true; this._zeichnen(); };
    // Auf-/Zu-Zustand über das Neuzeichnen hinweg halten
    inhalt.querySelector("#ausnahmen").ontoggle = (e) => { this._ausnahmenOffen = e.target.open; };
    inhalt.querySelector("#rechnen").onclick = () => this._neuBerechnen();
    inhalt.querySelector("#speichern").onclick = () => this._speichern();
    inhalt.querySelectorAll("[data-weg]").forEach((b) => (b.onclick = () => { this._ausnahmen.splice(+b.dataset.weg, 1); this._zeichnen(); }));
    inhalt.querySelectorAll("input[data-i]").forEach((el) => (el.onchange = () => {
      const a = this._ausnahmen[+el.dataset.i];
      a[el.dataset.f] = el.dataset.f === "quote" ? Number(el.value) : el.value;
    }));
  }
}

// Nach einem HA-Neustart lädt ein offener Tab die neue Modul-URL nach; die alte Version bleibt bis zum Neuladen.
if (!customElements.get("buerotage-panel")) customElements.define("buerotage-panel", BuerotagePanel);
