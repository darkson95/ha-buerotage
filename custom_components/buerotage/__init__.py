"""Bürotage: Büro-Quote je Monat aus dem Arbeitskalender."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any

import holidays
import voluptuous as vol

from homeassistant.components import panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.helpers.typing import ConfigType
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from . import calc
from .const import (
    CONF_ARBEIT,
    CONF_BUNDESLAND,
    CONF_DIENST,
    CONF_FREI_GANZ,
    CONF_FREI_HALB,
    CONF_KRANK_GANZ,
    CONF_KRANK_HALB,
    CONF_LAND,
    CONF_PRAEFIXE,
    CONF_QUOTE,
    CONF_TOLERANZ,
    CONF_URLAUB_GANZ,
    CONF_URLAUB_HALB,
    CONF_WOCHENTAGE,
    DEFAULTS,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.BUTTON, Platform.SENSOR]
STATIC_URL = "/buerotage_static"
_MONAT = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


@dataclass
class Laufzeit:
    """Was ein Eintrag zur Laufzeit hält (entry.runtime_data)."""

    coordinator: DataUpdateCoordinator
    store: Store
    ausnahmen: list[dict]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Einmal pro HA-Start: statische Dateien, Panel, WebSocket-Befehle."""
    www = Path(__file__).parent / "www"
    version = (await hass.async_add_executor_job((www / "buerotage-panel.js").stat)).st_mtime_ns
    await hass.http.async_register_static_paths([StaticPathConfig(STATIC_URL, str(www), cache_headers=False)])
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path="buerotage",
        webcomponent_name="buerotage-panel",
        # Sidebar-Titel gilt für alle Benutzer, deshalb nach Server-Sprache; das Panel selbst folgt dem Profil
        sidebar_title="Bürotage" if hass.config.language.startswith("de") else "Office days",
        sidebar_icon="mdi:office-building",
        module_url=f"{STATIC_URL}/buerotage-panel.js?v={version}",
    )
    websocket_api.async_register_command(hass, ws_jahr)
    websocket_api.async_register_command(hass, ws_quoten_setzen)
    websocket_api.async_register_command(hass, ws_neu_berechnen)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    store = Store(hass, 1, f"{DOMAIN}.quoten")
    # Einträge ohne „von“ stammen aus einem älteren Format und werden ignoriert.
    ausnahmen = [a for a in await store.async_load() or [] if "von" in a]

    async def aktualisieren() -> dict:
        return await _jahr_berechnen(hass, entry, dt_util.now().year)

    coordinator = DataUpdateCoordinator(
        hass, _LOGGER, config_entry=entry, name=DOMAIN, update_method=aktualisieren, update_interval=timedelta(hours=1)
    )
    entry.runtime_data = Laufzeit(coordinator, store, ausnahmen)
    await coordinator.async_config_entry_first_refresh()

    async def mitternacht(_jetzt) -> None:
        # Sensoren zeigen den Monat von now(): ohne Neuberechnung bis zu 1 h alter Monat bzw. am 1.1. kein Wert.
        await coordinator.async_refresh()

    entry.async_on_unload(async_track_time_change(hass, mitternacht, hour=0, minute=0, second=0))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_neu_laden))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _neu_laden(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Nach Änderung im Options-Dialog neu laden."""
    await hass.config_entries.async_reload(entry.entry_id)


async def _termine(hass: HomeAssistant, kalender: str, jahr: int) -> list[dict]:
    antwort = await hass.services.async_call(
        "calendar",
        "get_events",
        {"entity_id": kalender, "start_date_time": f"{jahr}-01-01 00:00:00", "end_date_time": f"{jahr + 1}-01-01 00:00:00"},
        blocking=True,
        return_response=True,
    )
    return antwort[kalender]["events"]


async def _jahr_berechnen(hass: HomeAssistant, entry: ConfigEntry, jahr: int) -> dict:
    o = {**DEFAULTS, **entry.options}
    feiertage = await hass.async_add_executor_job(
        lambda: set(holidays.country_holidays(o[CONF_LAND], subdiv=o.get(CONF_BUNDESLAND) or None, years=jahr))
    )
    monate = calc.jahr(
        jahr,
        await _termine(hass, o[CONF_ARBEIT], jahr),
        feiertage,
        o[CONF_PRAEFIXE],
        o[CONF_DIENST],
        o[CONF_URLAUB_GANZ],
        o[CONF_URLAUB_HALB],
        o[CONF_KRANK_GANZ],
        o[CONF_KRANK_HALB],
        entry.runtime_data.ausnahmen,
        o[CONF_QUOTE],
        o[CONF_TOLERANZ],
        dt_util.now().date(),
        o[CONF_WOCHENTAGE],
        o[CONF_FREI_GANZ],
        o[CONF_FREI_HALB],
    )
    return {
        "jahr": jahr,
        "monate": monate,
        "standard": o[CONF_QUOTE],
        "toleranz": o[CONF_TOLERANZ],
        "wochentage": len(o[CONF_WOCHENTAGE]),
        "berechnet": dt_util.now().isoformat(),
    }


def _laufzeit(hass: HomeAssistant) -> tuple[ConfigEntry, Laufzeit] | None:
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    return (entries[0], entries[0].runtime_data) if entries else None


@websocket_api.websocket_command({vol.Required("type"): "buerotage/year", vol.Required("year"): vol.All(int, vol.Range(2000, 2100))})
@websocket_api.async_response
async def ws_jahr(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Monatswerte eines Jahres, Standard-Quote und Ausnahmen liefern."""
    if not (lz := _laufzeit(hass)):
        connection.send_error(msg["id"], "not_loaded", "Office days is not set up")
        return
    entry, laufzeit = lz
    daten = laufzeit.coordinator.data
    if not daten or daten["jahr"] != msg["year"]:
        daten = await _jahr_berechnen(hass, entry, msg["year"])
    connection.send_result(msg["id"], {**daten, "ausnahmen": laufzeit.ausnahmen})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "buerotage/ausnahmen/set",
        vol.Required("ausnahmen"): [
            {
                vol.Required("von"): vol.All(str, vol.Match(_MONAT)),
                vol.Required("bis"): vol.All(str, vol.Match(_MONAT)),
                vol.Required("quote"): vol.All(vol.Coerce(float), vol.Range(0, 100)),
            }
        ],
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_quoten_setzen(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Alle Ausnahmen ersetzen (das Panel schickt immer die vollständige Liste)."""
    if not (lz := _laufzeit(hass)):
        connection.send_error(msg["id"], "not_loaded", "Office days is not set up")
        return
    _, laufzeit = lz
    ausnahmen = msg["ausnahmen"]
    if any(a["von"] > a["bis"] for a in ausnahmen):
        connection.send_error(msg["id"], "from_after_to", "From is after to")
        return
    if calc.ueberschneiden(ausnahmen):
        connection.send_error(msg["id"], "overlap", "Two exceptions overlap")
        return
    laufzeit.ausnahmen[:] = sorted(ausnahmen, key=lambda a: a["von"])
    await laufzeit.store.async_save(laufzeit.ausnahmen)
    await laufzeit.coordinator.async_refresh()
    connection.send_result(msg["id"], {"ausnahmen": laufzeit.ausnahmen})


@websocket_api.websocket_command({vol.Required("type"): "buerotage/refresh"})
@websocket_api.async_response
async def ws_neu_berechnen(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Laufendes Jahr sofort neu berechnen (wie der Button „Neu berechnen“)."""
    if not (lz := _laufzeit(hass)):
        connection.send_error(msg["id"], "not_loaded", "Office days is not set up")
        return
    await lz[1].coordinator.async_refresh()
    connection.send_result(msg["id"], {})
