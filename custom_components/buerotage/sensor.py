"""Sensoren für den aktuellen Monat (das Jahr zeigt das Panel)."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN

BESCHREIBUNGEN = [
    SensorEntityDescription(key="arbeitstage", name="Arbeitstage", icon="mdi:calendar-check"),
    SensorEntityDescription(key="abwesenheitstage", name="Abwesenheitstage", icon="mdi:beach"),
    SensorEntityDescription(key="buerotage", name="Bürotage Ist", icon="mdi:office-building"),
    SensorEntityDescription(key="mindest_buerotage", name="Mindest-Bürotage", icon="mdi:office-building-marker"),
    SensorEntityDescription(key="quote_soll", name="Büro-Quote Soll", native_unit_of_measurement=PERCENTAGE, icon="mdi:target"),
    SensorEntityDescription(
        key="quote_ist", name="Büro-Quote Ist", native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT, icon="mdi:percent",
    ),
    SensorEntityDescription(key="geleistet", name="Bürotage geleistet", icon="mdi:office-building-outline"),
    SensorEntityDescription(key="geplant", name="Bürotage geplant", icon="mdi:calendar-clock"),
    SensorEntityDescription(key="fehlend", name="Fehlende Bürotage", icon="mdi:calendar-alert"),
    SensorEntityDescription(key="frei", name="Freie Werktage", icon="mdi:calendar-blank"),
    SensorEntityDescription(
        key="status", translation_key="status", device_class=SensorDeviceClass.ENUM,
        options=["erfuellt", "toleriert", "unterschritten"], icon="mdi:traffic-light",
    ),
]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    coordinator = entry.runtime_data.coordinator
    async_add_entities(MonatsSensor(coordinator, entry, b) for b in BESCHREIBUNGEN)


class MonatsSensor(CoordinatorEntity, SensorEntity):
    """Ein Wert des laufenden Monats."""

    _attr_has_entity_name = True

    def __init__(self, coordinator, entry: ConfigEntry, beschreibung: SensorEntityDescription) -> None:
        super().__init__(coordinator)
        self.entity_description = beschreibung
        self._attr_unique_id = f"{entry.entry_id}_{beschreibung.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name="Bürotage", entry_type=DeviceEntryType.SERVICE
        )

    @property
    def native_value(self):
        jetzt = dt_util.now()
        daten = self.coordinator.data
        # Am Jahreswechsel bis zur nächsten Aktualisierung kein Wert statt des Dezembers.
        if not daten or daten["jahr"] != jetzt.year:
            return None
        return daten["monate"][jetzt.month - 1][self.entity_description.key]
