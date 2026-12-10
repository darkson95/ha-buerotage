"""Gemeinsame Fixtures: eigene Integration laden, Frontend-Abhängigkeiten auslassen."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture
def ohne_frontend(hass):
    """Panel und statische Pfade brauchen frontend/http; für die Tests als geladen markieren und abfangen."""
    hass.config.components.update({"frontend", "http", "panel_custom"})
    hass.http = MagicMock(async_register_static_paths=AsyncMock())
    with (
        patch("homeassistant.components.panel_custom.async_register_panel", AsyncMock()),
        patch("custom_components.buerotage._termine", AsyncMock(return_value=[])),
    ):
        yield
