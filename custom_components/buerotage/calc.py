"""Rechenlogik der Bürotage, ohne Home-Assistant-Import (getestet in tests/test_calc.py).

- Bürotag nur, wenn der Titel mit einem Präfix beginnt.
- Soll-Quote je Monat: Standard-Quote, außer ein Ausnahme-Zeitraum (von–bis) deckt den Monat ab.
- Werktage aus den Arbeitswochentagen ohne Feiertage und freie Tage statt aus dem workday-Kalender
  (der liefert nur das laufende und das nächste Jahr). Halb freie Tage zählen 0,5.
"""

from __future__ import annotations

from datetime import date, timedelta
from math import ceil
import re
from typing import Any

WOCHENTAGE = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
_DATUM = re.compile(r"^(\d{4}-)?\d{2}-\d{2}$")


def datum_gueltig(text: str) -> bool:
    """MM-TT (jedes Jahr) oder JJJJ-MM-TT (einmalig); 02-29 ist gültig (Schaltjahr 2000 zur Prüfung)."""
    if not _DATUM.match(text):
        return False
    try:
        date.fromisoformat(text if len(text) == 10 else f"2000-{text}")
    except ValueError:
        return False
    return True


def freie_tage(liste: list[str], jahr_: int) -> set[date]:
    """Tage eines Jahres aus MM-TT/JJJJ-MM-TT; 02-29 fällt in Jahren ohne Schalttag weg."""
    tage_ = set()
    for text in liste:
        try:
            d = date.fromisoformat(text if len(text) == 10 else f"{jahr_}-{text}")
        except ValueError:
            continue
        if d.year == jahr_:
            tage_.add(d)
    return tage_


def _tag(wert: Any) -> date:
    """Start/Ende eines Termins als Datum: 'YYYY-MM-DD', ISO-Zeitpunkt oder {'date'|'dateTime': …}."""
    if isinstance(wert, dict):
        wert = wert.get("date") or wert.get("dateTime")
    return date.fromisoformat(str(wert)[:10])


def tage(termin: dict) -> list[date]:
    """Alle Kalendertage eines Termins. Ende ist exklusiv, ein Termin ohne Dauer zählt einen Tag."""
    d0, d1 = _tag(termin["start"]), _tag(termin["end"])
    return [d0 + timedelta(days=i) for i in range(max((d1 - d0).days, 1))]


def _titel(termin: dict) -> str:
    return str(termin.get("summary") or "").strip().lower()


def quote_fuer(monat: str, ausnahmen: list[dict], standard: float) -> float:
    """Soll-Quote für 'YYYY-MM': die Ausnahme mit von ≤ Monat ≤ bis, sonst der Standard."""
    return next((a["quote"] for a in ausnahmen if a["von"] <= monat <= a["bis"]), standard)


def ueberschneiden(ausnahmen: list[dict]) -> bool:
    """True, wenn zwei Zeiträume sich überlappen (dann wäre die Quote eines Monats mehrdeutig)."""
    s = sorted(ausnahmen, key=lambda a: a["von"])
    return any(b["von"] <= a["bis"] for a, b in zip(s, s[1:]))


def status(buerotage: float, arbeitstage: float, quote: float, toleranz_tage: float, wochentage: int = 5) -> str:
    """erfuellt / toleriert / unterschritten.

    Toleriert: bis toleranz_tage Bürotage pro Arbeitswoche unter Soll (5 Tage: toleranz_tage × 20 Prozentpunkte).
    Auf 0,1 gerundet verglichen, wie die Anzeige (8,4 − 8,4 darf nicht an Gleitkomma-Resten scheitern).
    """
    mindest = arbeitstage * quote / 100
    toleriert = arbeitstage * max(quote - toleranz_tage * 100 / wochentage, 0) / 100
    if round(buerotage, 1) >= round(mindest, 1):
        return "erfuellt"
    return "toleriert" if round(buerotage, 1) >= round(toleriert, 1) else "unterschritten"


def jahr(
    jahr_: int,
    arbeit: list[dict],
    feiertage: set[date],
    buero_praefixe: list[str],
    dienst_praefixe: list[str],
    urlaub_ganz: list[str],
    urlaub_halb: list[str],
    krank_ganz: list[str],
    krank_halb: list[str],
    ausnahmen: list[dict],
    standard: float,
    toleranz_tage: float,
    heute: date | None = None,
    wochentage: list[str] | None = None,
    frei_ganz: list[str] = (),
    frei_halb: list[str] = (),
) -> list[dict]:
    """Zwölf Monatswerte für ein Kalenderjahr.

    heute: Stichtag für geleistet (bis einschließlich heute) und geplant/frei (ab morgen).
    wochentage: Arbeitswochentage als mon…sun, Standard Mo–Fr. frei_ganz/frei_halb: freie Tage der Firma.
    """
    heute = heute or date.today()
    arbeitswoche = {WOCHENTAGE.index(w) for w in (wochentage or WOCHENTAGE[:5])}

    def praefixe(liste: list[str]) -> tuple[str, ...]:
        return tuple(p.strip().lower() for p in liste if p.strip())

    def titel(liste: list[str]) -> set[str]:
        return {t.strip().lower() for t in liste if t.strip()}

    # Reihenfolge = Vorrang: exakte Abwesenheitstitel vor Präfixen, Dienstreise vor Büro
    regeln = [
        ("krank", titel(krank_ganz).__contains__),
        ("urlaub", titel(urlaub_ganz).__contains__),
        ("krank_halb", titel(krank_halb).__contains__),
        ("urlaub_halb", titel(urlaub_halb).__contains__),
        ("dienst", lambda t, p=praefixe(dienst_praefixe): bool(p) and t.startswith(p)),
        ("buero", lambda t, p=praefixe(buero_praefixe): bool(p) and t.startswith(p)),
    ]
    tage_je: dict[str, set[date]] = {k: set() for k, _ in regeln}
    for t in arbeit:
        tt = _titel(t)
        art = next((k for k, passt in regeln if passt(tt)), None)
        if art:
            tage_je[art].update(tage(t))
    frei = freie_tage(list(frei_ganz), jahr_)
    werk = set()
    tag = date(jahr_, 1, 1)
    while tag.year == jahr_:
        if tag.weekday() in arbeitswoche and tag not in feiertage and tag not in frei:
            werk.add(tag)
        tag += timedelta(days=1)
    # Halb freier Tag: 0,5 Werktag, Abwesenheit dort höchstens 0,5; Büro zählt trotzdem als ganzer Bürotag
    halb = freie_tage(list(frei_halb), jahr_) & werk
    gewicht = {d: 0.5 if d in halb else 1 for d in werk}

    ergebnis = []
    for m in range(1, 13):
        w = {d for d in werk if d.month == m}
        k = {art: tage_je[art] & w for art in tage_je}
        krank_g = k["krank"]
        urlaub_g = k["urlaub"] - krank_g          # krank im Urlaub zählt als krank
        ganz = krank_g | urlaub_g
        krank_h = k["krank_halb"] - ganz
        urlaub_h = k["urlaub_halb"] - ganz - (krank_h & halb)   # zwei Hälften am halb freien Tag: nur 0,5
        krank = sum(gewicht[d] for d in krank_g) + 0.5 * len(krank_h)
        urlaub = sum(gewicht[d] for d in urlaub_g) + 0.5 * len(urlaub_h)
        abwesend = krank + urlaub
        werktage = sum(gewicht[d] for d in w)
        arbeitstage = werktage - abwesend
        # Büro-Termin plus halbe Abwesenheit zählt als ganzer Bürotag.
        dienst = k["dienst"] - ganz
        buero = k["buero"] - ganz - dienst
        buerotage = len(buero) + len(dienst)
        geleistet = sum(1 for d in buero | dienst if d <= heute)
        # Frei: Werktage ab morgen ohne ganze Abwesenheit und ohne Büro-/Dienstreisetermin (halbe Abwesenheit bleibt frei)
        verfuegbar = sum(1 for d in w - ganz - buero - dienst if d > heute)
        monat = f"{jahr_}-{m:02d}"
        quote = quote_fuer(monat, ausnahmen, standard)
        mindest = round(arbeitstage * quote / 100, 1)
        ergebnis.append(
            {
                "monat": monat,
                "werktage": werktage,
                "urlaub": urlaub,
                "krank": krank,
                "abwesenheitstage": abwesend,
                "arbeitstage": arbeitstage,
                "buero": len(buero),
                "dienstreise": len(dienst),
                "buerotage": buerotage,
                "quote_soll": quote,
                "mindest_buerotage": mindest,
                "geleistet": geleistet,
                "geplant": buerotage - geleistet,
                # Nur ganze Bürotage möglich: 8,4 − 6 → 3
                "fehlend": max(ceil(round(mindest - buerotage, 1)), 0),
                "frei": verfuegbar,
                "quote_ist": round(buerotage / arbeitstage * 100, 1) if arbeitstage > 0 else 0.0,
                "status": status(buerotage, arbeitstage, quote, toleranz_tage, len(arbeitswoche)),
            }
        )
    return ergebnis
