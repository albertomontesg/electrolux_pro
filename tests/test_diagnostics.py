"""Tests for Electrolux Pro diagnostics."""

from unittest.mock import AsyncMock

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.electrolux_pro.const import DOMAIN
from custom_components.electrolux_pro.diagnostics import (
    async_get_config_entry_diagnostics,
    async_get_device_diagnostics,
)
from homeassistant.components.diagnostics import REDACTED
from homeassistant.const import CONF_ACCESS_TOKEN, CONF_API_KEY
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

from . import get_appliance_id, setup_integration


@pytest.mark.parametrize("appliance_fixture", ["supex_structured_oven"])
async def test_config_entry_diagnostics_redacts_secrets(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test config entry diagnostics returns appliance data with PII/secrets redacted."""
    await setup_integration(hass, mock_config_entry)

    diag = await async_get_config_entry_diagnostics(hass, mock_config_entry)

    assert diag["entry"]["data"][CONF_API_KEY] == REDACTED
    assert diag["entry"]["data"][CONF_ACCESS_TOKEN] == REDACTED
    assert diag["entry"]["data"]["refresh_token"] == REDACTED
    assert diag["appliance_count"] == 1
    assert len(diag["appliances"]) == 1

    app_diag = diag["appliances"][0]
    assert app_diag["appliance"]["applianceId"] == REDACTED
    assert app_diag["details"]["applianceInfo"]["serialNumber"] == REDACTED
    assert app_diag["state"]["applianceId"] == REDACTED
    assert app_diag["coordinator"]["last_update_success"] is True
    assert app_diag["coordinator"]["appliance_connected"] is True


@pytest.mark.parametrize("appliance_fixture", ["supex_structured_oven"])
async def test_device_diagnostics_redacts_secrets(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
) -> None:
    """Test device diagnostics returns single appliance data with PII redacted."""
    await setup_integration(hass, mock_config_entry)

    appliance_id = get_appliance_id("supex_structured_oven")
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, appliance_id), mock_config_entry.entry_id
    )
    assert device is not None

    diag = await async_get_device_diagnostics(hass, mock_config_entry, device)
    assert diag["appliance"]["applianceId"] == REDACTED
    assert diag["details"]["applianceInfo"]["serialNumber"] == REDACTED
    assert diag["coordinator"]["appliance_connected"] is True


@pytest.mark.parametrize("appliance_fixture", ["supex_structured_oven"])
async def test_device_diagnostics_unknown_device(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
) -> None:
    """Test device diagnostics returns error dict for unknown device."""
    await setup_integration(hass, mock_config_entry)

    dummy_device = device_registry.async_get_or_create(
        config_entry_id=mock_config_entry.entry_id,
        identifiers={(DOMAIN, "nonexistent_appliance")},
        name="Unknown",
    )
    diag = await async_get_device_diagnostics(hass, mock_config_entry, dummy_device)
    assert diag == {"error": "device_not_found"}
