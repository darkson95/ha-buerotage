"""Einrichtungs- und Options-Dialog, Setup/Unload und Diagnose."""

from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.buerotage.const import DEFAULTS, DOMAIN
from custom_components.buerotage.diagnostics import async_get_config_entry_diagnostics

EINGABE = {**DEFAULTS, "arbeit_kalender": "calendar.arbeit", "land": "DE"}


async def test_einrichtung(hass, ohne_frontend):
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert flow["type"] is FlowResultType.FORM
    # Ungültige Eingaben: Fehler am Feld, kein Eintrag
    flow = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {**EINGABE, "wochentage": [], "frei_halb": ["24.12."]}
    )
    assert flow["errors"] == {"wochentage": "keine_wochentage", "frei_halb": "datum_ungueltig"}
    flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {**EINGABE, "frei_halb": [" 12-24 ", ""]})
    assert flow["type"] is FlowResultType.CREATE_ENTRY
    assert flow["options"]["frei_halb"] == ["12-24"]
    assert flow["options"]["frei_ganz"] == []


async def test_optionen_leeren(hass, ohne_frontend):
    entry = MockConfigEntry(domain=DOMAIN, version=2, options={**EINGABE, "frei_ganz": ["12-31"]})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    eingabe = {k: v for k, v in EINGABE.items() if k not in ("frei_ganz", "frei_halb", "bundesland")}
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], eingabe)
    assert flow["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["frei_ganz"] == []   # geleertes Feld bleibt leer


async def test_setup_unload_diagnose(hass, ohne_frontend):
    entry = MockConfigEntry(domain=DOMAIN, version=2, options=EINGABE)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get("sensor.burotage_arbeitstage") is not None
    assert hass.states.get("sensor.burotage_freie_werktage") is not None

    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["options"]["wochentage"] == DEFAULTS["wochentage"]
    assert len(diag["daten"]["monate"]) == 12 and diag["daten"]["wochentage"] == 5

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED
