"""Button zum manuellen Neuberechnen (z. B. nach Änderungen im Kalender)."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities([NeuBerechnen(entry)])


class NeuBerechnen(ButtonEntity):
    _attr_has_entity_name = True
    _attr_name = "Neu berechnen"
    _attr_icon = "mdi:refresh"

    def __init__(self, entry: ConfigEntry) -> None:
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_neu_berechnen"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name="Bürotage", entry_type=DeviceEntryType.SERVICE
        )

    async def async_press(self) -> None:
        await self._entry.runtime_data.coordinator.async_refresh()
