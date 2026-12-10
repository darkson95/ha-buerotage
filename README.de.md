<img src="https://raw.githubusercontent.com/darkson95/ha-buerotage/main/custom_components/buerotage/brand/logo@2x.png" alt="Bürotage" height="96">

Deutsch · [English](README.md)

Home-Assistant-Integration, die aus einem Arbeitskalender die Bürotage je Monat zählt und gegen eine Soll-Quote (Präsenzpflicht) prüft. Ein Panel in der Seitenleiste zeigt das ganze Jahr, Sensoren liefern den laufenden Monat.

> Panel und Einrichtungsdialog gibt es auf Deutsch und Englisch. Das Panel folgt der Sprache im Benutzerprofil (Deutsch bei `de`, sonst Englisch), der Titel in der Seitenleiste der Server-Sprache.

![Panel Bürotage: Jahresübersicht](https://raw.githubusercontent.com/darkson95/ha-buerotage/main/assets/screenshots/panel.png)

## Installation

### Marketplace (empfohlen)

Voraussetzung: Home Assistant ab 2026.3, für den Marketplace ab 2026.11.

[![Repository im Marketplace deiner Home-Assistant-Instanz öffnen.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=darkson95&repository=ha-buerotage&category=integration)

1. Über den Knopf oben, oder *Einstellungen → Marketplace →* ⋮ *→ Add from link* und `darkson95/ha-buerotage` eingeben (eigene Repositories brauchen eine GitHub-Verbindung).
2. **Bürotage** installieren, Home Assistant neu starten.
3. *Einstellungen → Geräte & Dienste → Integration hinzufügen → Bürotage*.

### Manuell

`custom_components/buerotage/` nach `config/custom_components/` kopieren, Home Assistant neu starten und die Integration wie oben hinzufügen. Nur eine Instanz möglich.

## Kalender-Konventionen

Die Integration liest eine `calendar.*`-Entität mit einem ganztägigen Eintrag je Tag. Titel werden ohne Groß-/Kleinschreibung verglichen:

| Art | Regel (Standard) | Zählt |
|---|---|---|
| Krank | Titel genau `Krank`, halb `Krank Vormittag` / `Krank Nachmittag` | Abwesenheit 1 bzw. 0,5 |
| Urlaub | Titel genau `Urlaub`, halb `Urlaub Vormittag` / `Urlaub Nachmittag` | Abwesenheit 1 bzw. 0,5 |
| Dienstreise | Titel beginnt mit `Dienstreise` | Bürotag (eigene Spalte) |
| Büro | Titel beginnt mit `Büro` | Bürotag |
| alles andere | z. B. Merk-Einträge | nichts |

Die Reihenfolge ist der Vorrang je Tag: Krank vor Urlaub, ein ganzer Abwesenheitstag schlägt einen Bürotermin, Dienstreise und Büro am selben Tag zählen einmal. Büro plus halbe Abwesenheit zählt als ganzer Bürotag. Alle Titel und Präfixe sind einstellbar.

## Einstellungen

Einrichtungs- und Options-Dialog haben dieselben Felder.

| Feld | Standard | Bedeutung |
|---|---|---|
| Arbeitskalender | – | `calendar.*`-Entität |
| Land, Bundesland | Land aus der HA-Konfiguration, Bundesland leer | Feiertage über [`holidays`](https://pypi.org/project/holidays/) (z. B. `DE` / `HE`); leeres Bundesland = nur bundesweite Feiertage |
| Standard-Büro-Quote | 60 % | Soll für jeden Monat ohne Ausnahme |
| Arbeitswochentage | Mo–Fr | feste Arbeitswoche (Mehrfachauswahl); Mindest-Bürotage, „Ø Tage/Woche“ und Toleranz beziehen sich darauf |
| Toleranz | 0,5 Tage/Woche | Bürotage pro Arbeitswoche unter Soll, die noch als „toleriert“ gelten (5-Tage-Woche: 0,5 = 10 Prozentpunkte) |
| Präfixe für Bürotage | `Büro` | |
| Präfixe für Dienstreisen | `Dienstreise` | |
| Urlaub/Krank ganz und halb | siehe Tabelle oben | exakte Titel |
| Freie Tage der Firma, ganz / halb | leer | `MM-TT` (jedes Jahr) oder `JJJJ-MM-TT`, z. B. `12-24` |

**Ausnahmen** von der Standard-Quote (Zeitraum von–bis einschließlich, eigene Quote) pflegt man im Panel. Sie liegen im HA-Store `buerotage.quoten`; überlappende Zeiträume werden abgelehnt.

## Rechnung

```
Werktage          = Arbeitswochentage ohne Feiertage und freie Tage der Firma (halb frei = 0,5)
Arbeitstage       = Werktage − Urlaub − Krank
Bürotage          = Büro + Dienstreise (nur an Werktagen)
Mindest-Bürotage  = Arbeitstage × Soll-Quote
Status            = erfüllt (≥ Mindest) | toleriert (≥ Mindest − Toleranz) | unterschritten
Geleistet/geplant = Bürotage bis einschließlich heute / danach
Fehlend           = Mindest − Bürotage, aufgerundet auf ganze Tage
Freie Werktage    = Werktage ab morgen ohne ganze Abwesenheit und ohne Büro- oder Dienstreisetermin
```

An einem halb freien Tag zählt eine ganze Abwesenheit (oder zwei halbe) 0,5, ein Büro-Termin dort trotzdem als ganzer Bürotag.

Verglichen wird auf eine Nachkommastelle wie in der Anzeige. Die Werktage rechnet die Integration selbst, weil der Kalender der `workday`-Integration nur das laufende und das nächste Jahr liefert.

## Was die Integration anlegt

| Was | Inhalt |
|---|---|
| Panel „Bürotage“ / „Office days“ | Jahrestabelle mit Vor-/Folgejahr, Umschalter Übersicht/Details, Planungshinweis für den laufenden Monat, auf schmalen Bildschirmen Karten je Monat, aufklappbarer Ausnahmen-Editor (Speichern nur für Admins) |
| `sensor.burotage_*` | laufender Monat: Arbeitstage, Abwesenheitstage, Bürotage Ist, Mindest-Bürotage, Büro-Quote Soll/Ist, Bürotage geleistet/geplant, fehlende Bürotage, freie Werktage, Status (`erfuellt`/`toleriert`/`unterschritten`) |
| `button.burotage_neu_berechnen` | sofort neu berechnen |
| Diagnose | Optionen, Ausnahmen und letzter Rechenstand (Monatswerte, keine Kalendertitel) |
| WebSocket | `buerotage/year`, `buerotage/ausnahmen/set`, `buerotage/refresh` (vom Panel genutzt) |

<img src="https://raw.githubusercontent.com/darkson95/ha-buerotage/main/assets/screenshots/entities.png" alt="Geräteseite mit Sensoren und Button" width="360">

Das laufende Jahr wird stündlich berechnet, ein anderes Jahr beim Öffnen im Panel. Kalenderänderungen erscheinen also nach höchstens einer Stunde oder nach „Neu berechnen“.

## Entwicklung

Aufbau, Tests, Release-Ablauf und Erzeugen der Brand-Bilder: siehe [README (English)](README.md#development).

## Über dieses Projekt

Diese Integration ist vollständig mit [Claude](https://claude.ai) (Anthropic) entstanden, per Vibe Coding: Die KI hat den Code geschrieben, ich habe beschrieben, was ich brauche. Ich nutze sie täglich und habe die Ergebnisse gegen meinen eigenen Kalender geprüft, den Code aber **nicht Zeile für Zeile reviewt**. Nutzung auf eigenes Risiko. Issues und Pull Requests sind willkommen.

## Lizenz

[MIT](LICENSE)
