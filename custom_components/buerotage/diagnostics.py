"""Diagnose: Optionen, Ausnahmen und letzter Rechenstand (Monatswerte, keine Kalendertitel)."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    laufzeit = entry.runtime_data
    return {"options": dict(entry.options), "ausnahmen": laufzeit.ausnahmen, "daten": laufzeit.coordinator.data}
