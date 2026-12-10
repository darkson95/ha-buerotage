"""Test der Rechenlogik: python3 -m unittest discover tests (im Wurzelordner des Repos)."""

import sys
import unittest
from datetime import date
from pathlib import Path

# calc.py hat keinen HA-Import und lässt sich direkt laden
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "buerotage"))
from calc import datum_gueltig, freie_tage, jahr, quote_fuer, status, tage, ueberschneiden

# Büro, Dienstreise, Urlaub ganz/halb, Krank ganz/halb
REGELN = (["Büro"], ["Dienstreise", "Foundation"], ["Urlaub"], ["Urlaub Vormittag", "Urlaub Nachmittag"],
          ["Krank"], ["Krank Vormittag", "Krank Nachmittag"])


def t(start, end, summary=""):
    return {"start": start, "end": end, "summary": summary}


# März 2027: 23 Tage Mo–Fr, Feiertag zum Test auf Mo 15.03. gelegt
FEIERTAGE = {date(2027, 3, 15)}


class TestCalc(unittest.TestCase):
    def test_tage(self):
        self.assertEqual(len(tage(t("2027-03-01", "2027-03-06"))), 5)
        # Termin mit Uhrzeit am selben Tag zählt einen Tag
        self.assertEqual(len(tage(t("2027-03-01T09:00:00+01:00", "2027-03-01T17:00:00+01:00"))), 1)
        self.assertEqual(len(tage({"start": {"date": "2027-03-01"}, "end": {"date": "2027-03-03"}})), 2)

    def test_quote_ausnahmen(self):
        a = [{"von": "2026-01", "bis": "2026-11", "quote": 40}, {"von": "2027-07", "bis": "2027-07", "quote": 0}]
        self.assertEqual(quote_fuer("2025-12", a, 60), 60)
        self.assertEqual(quote_fuer("2026-01", a, 60), 40)
        self.assertEqual(quote_fuer("2026-11", a, 60), 40)
        self.assertEqual(quote_fuer("2026-12", a, 60), 60)
        self.assertEqual(quote_fuer("2027-07", a, 60), 0)
        self.assertFalse(ueberschneiden(a))
        self.assertTrue(ueberschneiden(a + [{"von": "2026-11", "bis": "2026-12", "quote": 50}]))

    def test_monat(self):
        arbeit = [
            t("2027-03-01", "2027-03-02", "Büro"),
            t("2027-03-01", "2027-03-02", "Release"),          # Marker, zählt nicht
            t("2027-03-02", "2027-03-03", "büro Nord"),   # Präfix ohne Groß-/Kleinschreibung
            t("2027-03-03", "2027-03-04", "Büro"),
            t("2027-03-03", "2027-03-04", "Urlaub Vormittag"), # halber Tag: 1 Bürotag, 0,5 Abwesenheit
            t("2027-03-04", "2027-03-05", "Büro"),
            t("2027-03-04", "2027-03-05", "Krank"),            # ganzer Tag schlägt Büro
            t("2027-03-05", "2027-03-06", "Seminar"),          # kein Präfix: Arbeitstag ohne Büro
            t("2027-03-08", "2027-03-11", "Urlaub"),           # 3 Tage
            t("2027-03-08", "2027-03-09", "Urlaub Nachmittag"),# halb am ganzen Urlaubstag zählt nicht extra
            t("2027-03-13", "2027-03-14", "Urlaub"),           # Samstag, kein Werktag
            t("2027-03-12", "2027-03-13", "Foundation Day"),
        ]
        m = jahr(2027, arbeit, FEIERTAGE, *REGELN, [{"von": "2027-01", "bis": "2027-12", "quote": 40}], 60, 0.5)[2]
        self.assertEqual(m["monat"], "2027-03")
        self.assertEqual(m["werktage"], 22)
        self.assertEqual(m["abwesenheitstage"], 4.5)   # Krank 1 + Urlaub 3 + halb 0,5
        self.assertEqual((m["krank"], m["urlaub"]), (1, 3.5))
        self.assertEqual((m["buero"], m["dienstreise"]), (3, 1))  # Foundation Day = Dienstreise
        self.assertEqual(m["arbeitstage"], 17.5)
        self.assertEqual(m["buerotage"], 4)            # 01., 02., 03., 12.
        self.assertEqual(m["mindest_buerotage"], 7.0)
        self.assertEqual(m["quote_ist"], 22.9)

    def test_geleistet_geplant_frei(self):
        arbeit = [
            t("2027-03-01", "2027-03-02", "Büro"),
            t("2027-03-03", "2027-03-04", "Büro"),               # heute: zählt als geleistet
            t("2027-03-04", "2027-03-05", "Dienstreise"),
            t("2027-03-05", "2027-03-06", "Urlaub"),             # ganz abwesend: nicht frei
            t("2027-03-08", "2027-03-09", "Urlaub Vormittag"),   # halb abwesend: bleibt frei
        ]
        ms = jahr(2027, arbeit, FEIERTAGE, *REGELN, [], 60, 0.5, date(2027, 3, 3))
        m = ms[2]
        self.assertEqual((m["geleistet"], m["geplant"], m["buerotage"]), (2, 1, 3))
        # Werktage ab 04.03.: 22 − 3 (01.–03.) = 19, − Dienstreise 04. − Urlaub 05. = 17
        self.assertEqual(m["frei"], 17)
        # 22 − 1,5 = 20,5 Arbeitstage × 60 % = 12,3 → 12,3 − 3 = 9,3 → 10
        self.assertEqual((m["mindest_buerotage"], m["fehlend"]), (12.3, 10))
        self.assertEqual((ms[1]["frei"], ms[3]["geleistet"]), (0, 0))   # Februar vorbei, April Zukunft
        self.assertEqual(jahr(2027, [], FEIERTAGE, *REGELN, [], 0, 0.5, date(2027, 3, 3))[2]["fehlend"], 0)

    def test_freie_tage(self):
        self.assertTrue(all(map(datum_gueltig, ["12-24", "02-29", "2027-05-07"])))
        self.assertFalse(any(map(datum_gueltig, ["12-32", "2027-02-29", "24.12.", "1224", ""])))
        self.assertEqual(freie_tage(["02-29", "12-24", "2028-01-03"], 2027), {date(2027, 12, 24)})
        self.assertEqual(freie_tage(["02-29"], 2028), {date(2028, 2, 29)})

    def test_halb_frei_dezember(self):
        # Dezember 2026 wie im Arbeitskalender: Urlaub ganz auch am 24. und 31., Büro an 6 Tagen
        buero = ["01", "03", "08", "09", "15", "22"]
        arbeit = [t(f"2026-12-{d}", f"2026-12-{int(d) + 1:02d}", "Büro") for d in buero] + [
            t("2026-12-11", "2026-12-12", "Urlaub"), t("2026-12-17", "2026-12-19", "Urlaub"),
            t("2026-12-24", "2026-12-25", "Urlaub"), t("2026-12-28", "2027-01-01", "Urlaub"),
        ]
        ft = {date(2026, 12, 25), date(2026, 12, 26)}
        ohne = jahr(2026, arbeit, ft, *REGELN, [], 60, 0.5, date(2026, 12, 10))[11]
        mit = jahr(2026, arbeit, ft, *REGELN, [], 60, 0.5, date(2026, 12, 10), frei_halb=["12-24", "12-31"])[11]
        self.assertEqual((ohne["werktage"], ohne["urlaub"], ohne["arbeitstage"]), (22, 8, 14))
        # Urlaub am halb freien Tag zählt nur 0,5: Arbeitstage und Mindest bleiben gleich
        self.assertEqual((mit["werktage"], mit["urlaub"], mit["arbeitstage"], mit["mindest_buerotage"]), (21, 7, 14, 8.4))
        ganz = jahr(2026, arbeit, ft, *REGELN, [], 60, 0.5, date(2026, 12, 10), frei_ganz=["12-24", "12-31"])[11]
        self.assertEqual((ganz["werktage"], ganz["urlaub"], ganz["arbeitstage"]), (20, 6, 14))

    def test_halb_frei_buero_und_haelften(self):
        arbeit = [
            t("2027-12-24", "2027-12-25", "Büro"),               # Fr, halb frei: ganzer Bürotag
            t("2027-12-31", "2028-01-01", "Krank Vormittag"),    # Fr, halb frei: beide Hälften zusammen 0,5
            t("2027-12-31", "2028-01-01", "Urlaub Nachmittag"),
        ]
        m = jahr(2027, arbeit, set(), *REGELN, [], 60, 0.5, date(2027, 1, 1), frei_halb=["12-24", "12-31"])[11]
        self.assertEqual((m["werktage"], m["buerotage"], m["krank"], m["urlaub"]), (22, 1, 0.5, 0))

    def test_teilzeit(self):
        # März 2027 Mo–Do: 19 Tage (5+5+5+4), Feiertag Mo 15.03. abgezogen → 18; Büro am Freitag zählt nicht
        arbeit = [t("2027-03-01", "2027-03-02", "Büro"), t("2027-03-05", "2027-03-06", "Büro")]
        m = jahr(2027, arbeit, FEIERTAGE, *REGELN, [], 40, 0.5, date(2027, 1, 1), ["mon", "tue", "wed", "thu"])[2]
        self.assertEqual((m["werktage"], m["buerotage"]), (18, 1))
        # 4-Tage-Woche: Toleranz 0,5 Tage = 12,5 pp; 20 Arbeitstage, 40 % → Mindest 8, toleriert ab 5,5
        self.assertEqual(status(6, 20, 40, 0.5, 4), "toleriert")
        self.assertEqual(status(5, 20, 40, 0.5, 4), "unterschritten")

    def test_status(self):
        # Werte aus dem Panel 2026: 14 Arbeitstage, 40 % → Mindest 5,6, toleriert ab 4,2
        self.assertEqual(status(5, 14, 40, 0.5), "toleriert")
        self.assertEqual(status(3, 13, 40, 0.5), "unterschritten")
        self.assertEqual(status(8, 20, 40, 0.5), "erfuellt")      # genau Mindest
        self.assertEqual(status(4, 20, 20, 0.5), "erfuellt")      # 20 × 0,2 = 4,0
        self.assertEqual(status(6, 14, 60, 0.5), "unterschritten")  # toleriert ab 7
        self.assertEqual(status(0, 10, 5, 0.5), "toleriert")      # Toleranzgrenze nicht unter 0 %

    def test_vorrang(self):
        arbeit = [
            t("2027-03-01", "2027-03-02", "Büro"),
            t("2027-03-01", "2027-03-02", "Dienstreise Berlin"),  # beides am selben Tag: einmal, als Dienstreise
            t("2027-03-02", "2027-03-04", "Urlaub"),
            t("2027-03-03", "2027-03-04", "Krank"),              # krank im Urlaub zählt als krank
            t("2027-03-04", "2027-03-05", "Krank Vormittag"),
            t("2027-03-04", "2027-03-05", "Urlaub Nachmittag"),  # zwei Hälften = 1 Tag
            t("2027-03-06", "2027-03-07", "Büro"),               # Samstag zählt nicht
        ]
        m = jahr(2027, arbeit, FEIERTAGE, *REGELN, [], 60, 0.5)[2]
        self.assertEqual((m["buero"], m["dienstreise"], m["buerotage"]), (0, 1, 1))
        self.assertEqual((m["krank"], m["urlaub"], m["abwesenheitstage"]), (1.5, 1.5, 3))

    def test_jahresgrenze_und_standard(self):
        # Krank 30.12.2026–03.01.2027: in 2027 nur Fr 01.01. (Feiertag) und Sa 02.01., beides kein Werktag
        arbeit = [t("2026-12-30", "2027-01-04", "Krank"), t("2027-01-04", "2027-01-05", "Büro")]
        ms = jahr(2027, arbeit, {date(2027, 1, 1)}, *REGELN, [], 60, 0.5)
        self.assertEqual(len(ms), 12)
        self.assertEqual(ms[0]["werktage"], 20)
        self.assertEqual(ms[0]["abwesenheitstage"], 0)
        self.assertEqual(ms[0]["buerotage"], 1)
        self.assertEqual(ms[0]["quote_soll"], 60)
        self.assertEqual(ms[0]["mindest_buerotage"], 12.0)


if __name__ == "__main__":
    unittest.main()
