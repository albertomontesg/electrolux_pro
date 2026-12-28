"""Tests for the Electrolux Cloud service hub device and binary sensors."""

from unittest.mock import AsyncMock

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.electrolux_pro.const import DOMAIN
from custom_components.electrolux_pro.diagnostics import async_get_device_diagnostics
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceEntryType

from . import get_appliance_id, setup_integration


@pytest.mark.parametrize("appliance_fixture", ["supex_structured_oven"])
async def test_cloud_service_hub_device_and_sensors(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
) -> None:
    """Test Electrolux Cloud service hub device, via_device link, and live SSE flip."""
    await setup_integration(hass, mock_config_entry)

    hub_device = device_registry.async_get_device_by_identifier(
        (DOMAIN, mock_config_entry.entry_id), mock_config_entry.entry_id
    )
    assert hub_device is not None
    assert hub_device.name == "Electrolux Cloud"
    assert hub_device.entry_type is DeviceEntryType.SERVICE
    assert hub_device.configuration_url == "https://developer.electrolux.one"

    appliance_device = device_registry.async_get_device_by_identifier(
        (DOMAIN, get_appliance_id("supex_structured_oven")),
        mock_config_entry.entry_id,
    )
    assert appliance_device is not None
    assert appliance_device.via_device_id == hub_device.id

    api_state = hass.states.get("binary_sensor.electrolux_cloud_api")
    sse_state = hass.states.get("binary_sensor.electrolux_cloud_live_stream")
    assert api_state is not None
    assert api_state.state == STATE_ON
    assert sse_state is not None
    assert sse_state.state == STATE_OFF

    # Simulate SSE stream opening and API disconnect transitions
    cloud_status = mock_config_entry.runtime_data.cloud_status
    cloud_status.set_sse_connected(True)
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.electrolux_cloud_live_stream").state == STATE_ON

    cloud_status.set_api_connected(False)
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.electrolux_cloud_api").state == STATE_OFF

    # Hub diagnostics works cleanly
    diag = await async_get_device_diagnostics(hass, mock_config_entry, hub_device)
    assert diag["hub"]["appliance_count"] == 1
    assert diag["hub"]["connected_appliances"] == 1
