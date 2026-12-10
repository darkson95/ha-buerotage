// Panel Bürotage: Jahrestabelle und Ausnahmen von der Standard-Quote. Plain Web Component, kein Build-Schritt.

// Texte nach Profil-Sprache: de, sonst en. Monatsnamen, Zahlen und Datum über Intl.
const TEXTE = {
  de: {
    titel: "Bürotage", status: { ok: "erfüllt", tol: "toleriert", unter: "unterschritten" }, laeuft: "läuft", monat: "Monat", jahr: "Jahr",
    // kurz: Kopf auf schmalen Bildschirmen
    spalten: {
      werktage: ["Werktage"], urlaub: ["Urlaub"], krank: ["Krank"], arbeitstage: ["Arbeitstage", "Arb."], buero: ["Büro"],
      dienstreise: ["Dienstreise", "", "Präfixe für Dienstreisen, zählen als Bürotag"], buerotage: ["Bürotage", "Büro", "Büro + Dienstreise"],
      mindest: ["Mindest", "Min."], differenz: ["Differenz", "Diff."], soll: ["Soll"], ist: ["Ist"],
      woche: ["Ø Tage/Woche", "Ø/Wo", "Bürotage pro Arbeitswoche im Schnitt des Monats"],
    },
    planung: (monat, g, p) => `${monat}: ${g} Bürotage geleistet, ${p} geplant.`,
    fehlend: (f, frei) => `Noch <b>${f}</b> Bürotage nötig, ${frei} freie Werktage übrig`,
    unerreichbar: " – nicht mehr erreichbar", erreicht: "Mindest-Bürotage erreicht.",
    vorjahr: "Vorjahr", folgejahr: "Folgejahr", uebersicht: "Übersicht", details: "Details", berechnet: "Berechnet",
    rechnet: "Rechnet …", neu: "↻ Neu berechnen", toleranz: (t) => `bis ${t} Tage pro Woche unter Soll`, laedt: "Lädt …",
    von: "von", bis: "bis", entfernen: "Entfernen", standardLeer: "der Standard", ausnahmen: "Ausnahmen von der Soll-Quote",
    ausnahmenHinweis: (st) => `Jeder Monat ohne Ausnahme hat ${st} (Standard, änderbar im Options-Dialog der Integration). Eine Ausnahme gilt von bis einschließlich bis.`,
    hinzufuegen: "+ Ausnahme hinzufügen", speichern: "Speichern",
    fehler: { not_loaded: "Bürotage ist nicht eingerichtet", from_after_to: "„von“ liegt nach „bis“", overlap: "Zwei Ausnahmen überschneiden sich" },
  },
  en: {
    titel: "Office days", status: { ok: "met", tol: "tolerated", unter: "below target" }, laeuft: "now", monat: "Month", jahr: "Year",
    spalten: {
      werktage: ["Working days", "Work."], urlaub: ["Vacation"], krank: ["Sick"], arbeitstage: ["Workdays", "Wd."], buero: ["Office"],
      dienstreise: ["Business trip", "", "Business trip prefixes, count as office day"], buerotage: ["Office days", "Off.", "Office + business trip"],
      mindest: ["Minimum", "Min."], differenz: ["Difference", "Diff."], soll: ["Target"], ist: ["Actual", "Act."],
      woche: ["Ø days/week", "Ø/wk", "Office days per work week, monthly average"],
    },
    planung: (monat, g, p) => `${monat}: ${g} office days done, ${p} planned.`,
    fehlend: (f, frei) => `<b>${f}</b> more office days needed, ${frei} free working days left`,
    unerreichbar: " – no longer reachable", erreicht: "Minimum office days reached.",
    vorjahr: "Previous year", folgejahr: "Next year", uebersicht: "Overview", details: "Details", berechnet: "Calculated",
    rechnet: "Calculating …", neu: "↻ Recalculate", toleranz: (t) => `up to ${t} days per week below target`, laedt: "Loading …",
    von: "from", bis: "to", entfernen: "Remove", standardLeer: "the default", ausnahmen: "Exceptions to the target quota",
    ausnahmenHinweis: (st) => `Every month without an exception uses ${st} (default, set in the integration's options). An exception applies from–to, inclusive.`,
    hinzufuegen: "+ Add exception", speichern: "Save",
    fehler: { not_loaded: "Office days is not set up", from_after_to: "“From” is after “to”", overlap: "Two exceptions overlap" },
  },
};
// Ein Panel je Seite: Sprache modulweit, gesetzt im hass-Setter
let sprache = "de";
let T = TEXTE.de;
const STATUS = { ok: { klasse: "ok" }, tol: { klasse: "tol" }, unter: { klasse: "unter" } };
// kern: auch in der Übersicht
const SPALTEN = [
  { k: "werktage" }, { k: "urlaub" }, { k: "krank" }, { k: "arbeitstage", kern: true }, { k: "buero" }, { k: "dienstreise" },
  { k: "buerotage", kern: true }, { k: "mindest", kern: true }, { k: "differenz", kern: true }, { k: "soll" }, { k: "ist", kern: true }, { k: "woche" },
];
const spalte = (k) => { const [text, kurz, titel] = T.spalten[k]; return { text, kurz: kurz || text, titel }; };
const monat = (i) => new Intl.DateTimeFormat(sprache, { month: "long" }).format(new Date(2000, i, 1));
const zahl = (v, st = 1) => (v === null || v === undefined ? "–" : Number(v).toLocaleString(sprache, { maximumFractionDigits: st }));
// Bürotage pro Arbeitswoche im Schnitt: Quote × Arbeitstage pro Woche
const proWoche = (buero, arbeit, woche) => (arbeit > 0 ? zahl((buero / arbeit) * woche) : "–");
const fehlertext = (e) => T.fehler[e.code] || e.message || String(e);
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
    const neu = (hass.locale && hass.locale.language) || hass.language || "en";
    const wechsel = neu !== sprache;
    if (erstes || wechsel) {
      sprache = neu;
      T = neu.startsWith("de") ? TEXTE.de : TEXTE.en;
    }
    if (erstes) {
      this._rahmen();
      this._laden();
    } else if (wechsel) {
      // Profil-Sprache geändert: ohne Neuladen neu zeichnen
      this._rahmen();
      this._zeichnen();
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
      <div class="kopf"><ha-menu-button></ha-menu-button><span class="titel">${T.titel}</span></div>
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
      this._fehler = fehlertext(e);
    }
    this._zeichnen();
  }

  async _speichern() {
    this._fehler = "";
    try {
      await this._hass.callWS({ type: "buerotage/ausnahmen/set", ausnahmen: this._ausnahmen.filter((a) => a.von && a.bis) });
      await this._laden();
    } catch (e) {
      this._fehler = fehlertext(e);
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
      fehler = fehlertext(e);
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
        name: `<span class="lang">${monat(i)}</span><span class="kurz">${monat(i).slice(0, 3)}</span>${aktuell ? `<span class="jetzt">${T.laeuft}</span>` : ""}`,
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
      name: T.jahr, st: null, summe: true,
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
    const kopf = spalten.map((s) => { const t = spalte(s.k); return `<th${t.titel ? ` title="${t.titel}"` : ""}><span class="lang">${t.text}</span><span class="kurz">${t.kurz}</span></th>`; }).join("");
    const reihen = zeilen.map((z) => `<tr class="${z.summe ? "summe" : z.st ? z.st.klasse : ""}" title="${z.st ? T.status[z.st.klasse] : ""}">
        <td>${z.name}</td>${spalten.map((s) => `<td${s.k === "buerotage" ? ' class="fett"' : ""}>${z.w[s.k]}</td>`).join("")}</tr>`);
    return `<div class="rahmen${this._details ? " details" : ""}"><table>
      <thead><tr><th>${T.monat}</th>${kopf}</tr></thead>
      <tbody>${reihen.join("")}</tbody></table></div>`;
  }

  // Details auf schmalen Bildschirmen: eine Karte je Monat statt 13 Spalten
  _karten(zeilen) {
    return `<div class="karten">${zeilen.map((z) => `<div class="karte ${z.summe ? "summe" : z.st ? z.st.klasse : ""}">
        <div class="karte-kopf"><span>${z.name}</span>${z.w.differenz}</div>
        <dl>${SPALTEN.filter((s) => s.k !== "differenz" && z.w[s.k] !== "").map((s) => `<div><dt>${spalte(s.k).text}</dt><dd>${z.w[s.k]}</dd></div>`).join("")}</dl>
      </div>`).join("")}</div>`;
  }

  // Planungshilfe nur für den laufenden Monat: vergangene sind ganz geleistet, künftige ganz geplant
  _planung() {
    const jetzt = new Date();
    const m = this._daten.jahr === jetzt.getFullYear() && this._daten.monate[jetzt.getMonth()];
    if (!m) return "";
    const rest = m.fehlend > 0
      ? `${T.fehlend(zahl(m.fehlend), zahl(m.frei))}${m.fehlend > m.frei ? T.unerreichbar : ""}.`
      : T.erreicht;
    return `<p class="hinweis planung">${T.planung(monat(jetzt.getMonth()), zahl(m.geleistet), zahl(m.geplant))} ${rest}</p>`;
  }

  _inhalt() {
    const zeilen = this._zeilen();
    return this._planung() + this._tabelle(zeilen) + (this._details ? this._karten(zeilen) : "");
  }

  _ausnahmenEditor() {
    const zeilen = this._ausnahmen
      .map((a, i) => `<div class="ausnahme">
        <label>${T.von}</label><input type="month" data-i="${i}" data-f="von" value="${esc(a.von)}">
        <label>${T.bis}</label><input type="month" data-i="${i}" data-f="bis" value="${esc(a.bis)}">
        <input type="number" min="0" max="100" step="1" data-i="${i}" data-f="quote" value="${esc(a.quote)}"> <label>%</label>
        <button class="weg" data-weg="${i}" title="${T.entfernen}">✕</button></div>`)
      .join("");
    const standard = this._daten ? `${zahl(this._daten.standard)} %` : T.standardLeer;
    // Gespeicherte Anzahl im Titel, nicht die ungespeicherten Zeilen im Editor
    const anzahl = this._daten ? this._daten.ausnahmen.length : this._ausnahmen.length;
    return `<details id="ausnahmen" ${this._ausnahmenOffen ? "open" : ""}>
      <summary><h2>${T.ausnahmen} <span class="anzahl">${anzahl}</span></h2></summary>
      <p class="hinweis">${T.ausnahmenHinweis(standard)}</p>
      ${zeilen}
      <div class="aktionen"><button id="neu">${T.hinzufuegen}</button><button class="primaer" id="speichern">${T.speichern}</button></div>
    </details>`;
  }

  _zeichnen() {
    const inhalt = this.shadowRoot.getElementById("inhalt");
    inhalt.innerHTML = `
      <ha-card>
        <div class="leiste">
          <div class="jahr"><button class="rund" id="zurueck" title="${T.vorjahr}">‹</button><span>${this._jahr}</span><button class="rund" id="vor" title="${T.folgejahr}">›</button></div>
          <div class="ansicht"><button id="uebersicht" class="${this._details ? "" : "an"}">${T.uebersicht}</button><button id="details" class="${this._details ? "an" : ""}">${T.details}</button></div>
          <div class="stand">
            ${this._daten ? `<span>${T.berechnet} ${new Date(this._daten.berechnet).toLocaleString(sprache, { dateStyle: "medium", timeStyle: "short" })}</span>` : ""}
            <button id="rechnen" ${this._rechnet ? "disabled" : ""}>${this._rechnet ? T.rechnet : T.neu}</button>
          </div>
          <div class="legende">
            <span><i class="punkt ok"></i>${T.status.ok}</span>
            <span><i class="punkt tol"></i>${T.status.tol}${this._daten ? ` (${T.toleranz(zahl(this._daten.toleranz))})` : ""}</span>
            <span><i class="punkt unter"></i>${T.status.unter}</span>
          </div>
        </div>
        ${this._fehler ? `<div class="fehler">${esc(this._fehler)}</div>` : ""}
        ${this._daten ? this._inhalt() : this._fehler ? "" : T.laedt}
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
