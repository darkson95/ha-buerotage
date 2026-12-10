"""Einrichtungs- und Options-Dialog: Kalender und Titelregeln."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
)

from .calc import WOCHENTAGE, datum_gueltig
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

_KALENDER = EntitySelector(EntitySelectorConfig(domain="calendar"))
_LISTE = TextSelector(TextSelectorConfig(multiple=True))
_TEXT = TextSelector()
_QUOTE = NumberSelector(NumberSelectorConfig(min=0, max=100, step=1, unit_of_measurement="%", mode=NumberSelectorMode.BOX))
_WOCHENTAGE = SelectSelector(
    SelectSelectorConfig(options=WOCHENTAGE, multiple=True, translation_key="wochentage", mode=SelectSelectorMode.LIST)
)
_TOLERANZ = NumberSelector(NumberSelectorConfig(min=0, max=5, step=0.1, unit_of_measurement="Tage/Woche", mode=NumberSelectorMode.BOX))


def _schema(werte: dict[str, Any]) -> vol.Schema:
    """Ein Schema für beide Dialoge, vorbelegt mit den aktuellen Werten."""
    w = {**DEFAULTS, **werte}

    def feld(key: str) -> vol.Required:
        return vol.Required(key, default=w[key]) if key in w else vol.Required(key)

    return vol.Schema(
        {
            feld(CONF_ARBEIT): _KALENDER,
            feld(CONF_LAND): _TEXT,
            # Optional mit suggested_value: ein geleertes Feld bleibt leer statt auf den alten Wert zurückzufallen
            vol.Optional(CONF_BUNDESLAND, description={"suggested_value": w.get(CONF_BUNDESLAND)}): _TEXT,
            feld(CONF_QUOTE): _QUOTE,
            feld(CONF_TOLERANZ): _TOLERANZ,
            feld(CONF_PRAEFIXE): _LISTE,
            feld(CONF_DIENST): _LISTE,
            feld(CONF_URLAUB_GANZ): _LISTE,
            feld(CONF_URLAUB_HALB): _LISTE,
            feld(CONF_KRANK_GANZ): _LISTE,
            feld(CONF_KRANK_HALB): _LISTE,
            feld(CONF_WOCHENTAGE): _WOCHENTAGE,
            # suggested_value statt default: sonst ließe sich eine Liste nicht mehr leeren
            vol.Optional(CONF_FREI_GANZ, description={"suggested_value": w[CONF_FREI_GANZ]}): _LISTE,
            vol.Optional(CONF_FREI_HALB, description={"suggested_value": w[CONF_FREI_HALB]}): _LISTE,
        }
    )


def _fehler(eingabe: dict[str, Any]) -> dict[str, str]:
    """Prüft Wochentage und freie Tage; Schlüssel = Feld, Wert = Übersetzungsschlüssel."""
    fehler = {}
    if not eingabe.get(CONF_WOCHENTAGE):
        fehler[CONF_WOCHENTAGE] = "keine_wochentage"
    for k in (CONF_FREI_GANZ, CONF_FREI_HALB):
        if not all(datum_gueltig(t) for t in eingabe.get(k, [])):
            fehler[k] = "datum_ungueltig"
    return fehler


def _bereinigt(eingabe: dict[str, Any]) -> dict[str, Any]:
    """Leere Listeneinträge und Leerzeichen am Rand entfernen; geleerte freie Tage als leere Liste."""
    return {CONF_FREI_GANZ: [], CONF_FREI_HALB: []} | {
        k: [s.strip() for s in v if s.strip()] if isinstance(v, list) else v
        for k, v in eingabe.items()
    }


class BuerotageConfigFlow(ConfigFlow, domain=DOMAIN):
    """Einrichtung, nur eine Instanz (single_config_entry im Manifest)."""

    VERSION = 2

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        fehler = {}
        if user_input is not None:
            eingabe = _bereinigt(user_input)
            if not (fehler := _fehler(eingabe)):
                # Alles in options: der Options-Dialog ändert dieselben Felder.
                return self.async_create_entry(title="Bürotage", data={}, options=eingabe)
            werte = eingabe
        else:
            werte = {CONF_LAND: self.hass.config.country} if self.hass.config.country else {}
        return self.async_show_form(step_id="user", data_schema=_schema(werte), errors=fehler)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return BuerotageOptionsFlow()


class BuerotageOptionsFlow(OptionsFlow):
    """Kalender und Titelregeln nachträglich ändern."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        fehler = {}
        werte = dict(self.config_entry.options)
        if user_input is not None:
            eingabe = _bereinigt(user_input)
            if not (fehler := _fehler(eingabe)):
                return self.async_create_entry(data=eingabe)
            werte = eingabe
        return self.async_show_form(step_id="init", data_schema=_schema(werte), errors=fehler)
