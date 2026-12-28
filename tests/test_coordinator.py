"""Tests for ElectroluxDataUpdateCoordinator error and cloud status handling."""

from unittest.mock import AsyncMock

from electrolux_group_developer_sdk.client.client_exception import (
    ApplianceClientException,
)
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant

from . import get_appliance_id, setup_integration


@pytest.mark.parametrize("appliance_fixture", ["dish_washer"])
async def test_coordinator_refresh_failure_updates_cloud_api_status(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test refresh failures mark cloud API disconnected and recovery restores it."""
    appliance_id = get_appliance_id("dish_washer")
    await setup_integration(hass, mock_config_entry)
    coordinator = mock_config_entry.runtime_data.coordinators[appliance_id]

    assert hass.states.get("binary_sensor.electrolux_cloud_api").state == STATE_ON

    # Simulate ApplianceClientException on refresh
    appliances.get_appliance_state.side_effect = ApplianceClientException(
        status=503, message="Service Unavailable"
    )
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert coordinator.last_update_success is False
    assert hass.states.get("binary_sensor.electrolux_cloud_api").state == STATE_OFF

    # Simulate ValueError on refresh
    appliances.get_appliance_state.side_effect = ValueError("bad payload")
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert coordinator.last_update_success is False

    # Recover cleanly
    state = await appliances.get_appliance_data()
    appliances.get_appliance_state.side_effect = None
    appliances.get_appliance_state.return_value = state[0].state
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert coordinator.last_update_success is True
    assert hass.states.get("binary_sensor.electrolux_cloud_api").state == STATE_ON


@pytest.mark.parametrize("appliance_fixture", ["dish_washer"])
async def test_coordinator_handles_none_data_safely(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test appliance_connected and callback_handle_event guard None coordinator data."""
    appliance_id = get_appliance_id("dish_washer")
    await setup_integration(hass, mock_config_entry)
    coordinator = mock_config_entry.runtime_data.coordinators[appliance_id]

    coordinator.data = None  # type: ignore[assignment]
    assert coordinator.appliance_connected is False
    coordinator.callback_handle_event(
        {"applianceId": appliance_id, "property": "timeToEnd", "value": 100}
    )
