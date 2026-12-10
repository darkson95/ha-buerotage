<img src="https://raw.githubusercontent.com/darkson95/ha-buerotage/main/custom_components/buerotage/brand/logo@2x.png" alt="Bürotage" height="96">

[Deutsch](README.de.md) · English

Home Assistant integration that counts office days per month from a work calendar and checks them against an office-presence quota. A sidebar panel shows the whole year; sensors expose the current month.

> Panel and setup dialog are available in English and German. The panel follows the language of your user profile (German for `de`, English otherwise); the sidebar title follows the server language.

![Panel Bürotage: year overview](https://raw.githubusercontent.com/darkson95/ha-buerotage/main/assets/screenshots/panel.png)

## Installation

### Marketplace (recommended)

Requires Home Assistant 2026.3 or newer (2026.11+ for the Marketplace).

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=darkson95&repository=ha-buerotage&category=integration)

1. Click the button above, or go to *Settings → Marketplace →* ⋮ *→ Add from link* and enter `darkson95/ha-buerotage` (custom repositories need a GitHub connection).
2. Install **Bürotage**, restart Home Assistant.
3. *Settings → Devices & services → Add integration → Bürotage*.

### Manual

Copy `custom_components/buerotage/` into your `config/custom_components/`, restart Home Assistant and add the integration as above. Only one instance is allowed.

## Calendar conventions

The integration reads one `calendar.*` entity with an all-day event per day. Titles are matched case-insensitively:

| Type | Default rule | Counts as |
|---|---|---|
| Sick | title equals `Krank`; half day `Krank Vormittag` / `Krank Nachmittag` | absence 1 / 0.5 |
| Vacation | title equals `Urlaub`; half day `Urlaub Vormittag` / `Urlaub Nachmittag` | absence 1 / 0.5 |
| Business trip | title starts with `Dienstreise` | office day (own column) |
| Office | title starts with `Büro` | office day |
| anything else | e.g. reminders | nothing |

The order is the precedence per day: sick beats vacation, a full absence beats an office event, business trip and office on the same day count once. Office plus a half-day absence counts as one office day. All titles and prefixes are configurable.

## Options

Setup and options dialog share the same fields.

| Field | Default | Meaning |
|---|---|---|
| Work calendar | – | `calendar.*` entity |
| Country, subdivision | country from HA config, subdivision empty | public holidays via [`holidays`](https://pypi.org/project/holidays/) (e.g. `DE` / `HE`); empty subdivision = nationwide holidays only |
| Default office quota | 60 % | target for every month without an exception |
| Working weekdays | Mon–Fri | your fixed work week (multiple choice); minimum, *Ø days/week* and tolerance refer to it |
| Tolerance | 0.5 days/week | office days per work week below target that still count as *toleriert* (5-day week: 0.5 = 10 percentage points) |
| Office prefixes | `Büro` | |
| Business trip prefixes | `Dienstreise` | |
| Vacation / sick titles (full, half) | see table above | exact titles |
| Company days off, full / half | empty | `MM-DD` (every year) or `YYYY-MM-DD`, e.g. `12-24` |

Quota **exceptions** (month range from–to, inclusive, with its own quota) are edited in the panel and stored in the HA store `buerotage.quoten`. Overlapping ranges are rejected.

## Calculation

```
Working days      = working weekdays without public holidays and company days off (half day off = 0.5)
Workdays          = Working days − vacation − sick
Office days       = office + business trip (working days only)
Minimum           = Workdays × target quota
Status            = erfuellt (≥ minimum) | toleriert (≥ minimum − tolerance) | unterschritten
Done / planned    = office days up to and including today / after today
Missing           = minimum − office days, rounded up to whole days
Free working days = working days from tomorrow without full absence and without office or business trip event
```

On a company half day off, a full absence (or two half ones) counts 0.5; an office event there still counts as a full office day.

Values are compared rounded to one decimal, like the display. Working days are computed by the integration because the `workday` calendar only covers the current and next year.

## What you get

| Item | Content |
|---|---|
| Panel *Office days* / *Bürotage* | year table with previous/next year, switch overview/details, planning hint for the current month, one card per month on narrow screens, collapsible exception editor (saving requires admin) |
| `sensor.burotage_*` | current month: workdays, absence days, office days, minimum office days, quota target/actual, office days done/planned, missing office days, free working days, status (`erfuellt` / `toleriert` / `unterschritten`) |
| `button.burotage_neu_berechnen` | recalculate now |
| Diagnostics | options, exceptions and last calculation (monthly values, no calendar titles) |
| WebSocket | `buerotage/year`, `buerotage/ausnahmen/set`, `buerotage/refresh` (used by the panel) |

<img src="https://raw.githubusercontent.com/darkson95/ha-buerotage/main/assets/screenshots/entities.png" alt="Device page with sensors and button" width="360">

The current year is recalculated hourly, other years when opened in the panel. Calendar changes therefore show up within an hour or after *Recalculate*.

## Development

```
custom_components/buerotage/   integration (calc.py holds all logic, no HA import)
  www/buerotage-panel.js       panel as a plain web component, no build step
  brand/                       icon and logo (PNG), loaded by HA 2026.3+
assets/                        SVG sources of icon and logo
tests/                         unit tests for calc.py
tests_ha/                      HA tests (setup, options flow, unload, diagnostics)
```

```sh
python3 -m unittest discover tests
node --check custom_components/buerotage/www/buerotage-panel.js
pip install pytest-homeassistant-custom-component holidays && python -m pytest   # needs Python 3.14
```

- For local development, symlink `custom_components/buerotage` from this repo into `config/custom_components/` (a relative link inside the config directory works in containers).
- Python **and** panel JS changes need a Home Assistant restart: the module URL carries `?v=<mtime at startup>`, a browser reload is not enough.
- Release: bump `version` in `manifest.json`, commit, push the tag `vX.Y.Z`. CI creates the GitHub release once all checks pass and the tag matches the manifest version. The Marketplace uses the latest release.
- CI (`.github/workflows/validate.yml`) runs the HACS action, hassfest, the unit tests and the HA tests.
- Brand PNGs from `assets/*.svg`, e.g. with `rsvg-convert` + ImageMagick + Roboto: `icon.png` 256², `icon@2x.png` 512², `logo.png` / `dark_logo.png` 128 px high, `@2x` 256 px; dark logo with white text.

## About this project

This integration was built entirely with [Claude](https://claude.ai) (Anthropic) by vibe coding: the AI wrote the code, I described what I needed. I use it daily and checked the results against my own calendar, but I have **not reviewed the code line by line**. Use it at your own risk. Issues and pull requests are welcome.

## License

[MIT](LICENSE)
