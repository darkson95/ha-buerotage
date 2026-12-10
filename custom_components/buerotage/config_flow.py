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
    TextSelector,
    TextSelectorConfig,
)

from .const import (
    CONF_ARBEIT,
    CONF_BUNDESLAND,
    CONF_DIENST,
    CONF_KRANK_GANZ,
    CONF_KRANK_HALB,
    CONF_LAND,
    CONF_PRAEFIXE,
    CONF_QUOTE,
    CONF_TOLERANZ,
    CONF_URLAUB_GANZ,
    CONF_URLAUB_HALB,
    DEFAULTS,
    DOMAIN,
)

_KALENDER = EntitySelector(EntitySelectorConfig(domain="calendar"))
_LISTE = TextSelector(TextSelectorConfig(multiple=True))
_TEXT = TextSelector()
_QUOTE = NumberSelector(NumberSelectorConfig(min=0, max=100, step=1, unit_of_measurement="%", mode=NumberSelectorMode.BOX))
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
        }
    )


def _bereinigt(eingabe: dict[str, Any]) -> dict[str, Any]:
    """Leere Listeneinträge und Leerzeichen am Rand entfernen."""
    return {
        k: [s.strip() for s in v if s.strip()] if isinstance(v, list) else v
        for k, v in eingabe.items()
    }


class BuerotageConfigFlow(ConfigFlow, domain=DOMAIN):
    """Einrichtung, nur eine Instanz (single_config_entry im Manifest)."""

    VERSION = 2

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            # Alles in options: der Options-Dialog ändert dieselben Felder.
            return self.async_create_entry(title="Bürotage", data={}, options=_bereinigt(user_input))
        land = {CONF_LAND: self.hass.config.country} if self.hass.config.country else {}
        return self.async_show_form(step_id="user", data_schema=_schema(land))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return BuerotageOptionsFlow()


class BuerotageOptionsFlow(OptionsFlow):
    """Kalender und Titelregeln nachträglich ändern."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=_bereinigt(user_input))
        return self.async_show_form(step_id="init", data_schema=_schema(dict(self.config_entry.options)))
