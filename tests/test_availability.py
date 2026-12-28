"""Tests for strict offline availability and transition-only logging."""

import logging
from unittest.mock import AsyncMock

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant

from . import get_appliance_id, setup_integration


@pytest.mark.parametrize("appliance_fixture", ["tumble_dryer"])
async def test_offline_appliance_entities_unavailable_except_connectivity(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Offline appliance marks operational entities unavailable while connectivity stays off."""
    with caplog.at_level(logging.INFO):
        await setup_integration(hass, mock_config_entry)

    # Connectivity stays available and reports 'off'
    conn = hass.states.get("binary_sensor.dryer_connection_state")
    assert conn is not None
    assert conn.state == STATE_OFF

    # Operational entities are unavailable (not unknown/stale)
    for entity_id in (
        "sensor.dryer_appliance_state",
        "binary_sensor.dryer_door_state",
        "select.dryer_program",
        "button.dryer_appliance_start",
    ):
        state = hass.states.get(entity_id)
        assert state is not None
        assert state.state == STATE_UNAVAILABLE

    appliance_id = get_appliance_id("tumble_dryer")
    assert caplog.text.count(f"Appliance {appliance_id} is unavailable") == 1


@pytest.mark.parametrize("appliance_fixture", ["dish_washer"])
async def test_connectivity_transition_logging_no_spam(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Transitioning offline->online logs once per transition without spamming."""
    appliance_id = get_appliance_id("dish_washer")

    with caplog.at_level(logging.INFO):
        await setup_integration(hass, mock_config_entry)
        caplog.clear()

        # Initially connected
        assert hass.states.get("binary_sensor.dish_washer_connection_state").state == STATE_ON
        assert hass.states.get("sensor.dish_washer_appliance_state").state != STATE_UNAVAILABLE

        handle_event = appliances.add_listener.call_args.args[1]

        # Emit multiple disconnected SSE events -> single WARNING
        for _ in range(3):
            handle_event(
                {
                    "applianceId": appliance_id,
                    "property": "connectionState",
                    "value": "disconnected",
                }
            )
            await hass.async_block_till_done()

        assert hass.states.get("binary_sensor.dish_washer_connection_state").state == STATE_OFF
        assert hass.states.get("sensor.dish_washer_appliance_state").state == STATE_UNAVAILABLE
        assert caplog.text.count(f"Appliance {appliance_id} is unavailable") == 1

        # Emit multiple connected SSE events -> single INFO
        for _ in range(3):
            handle_event(
                {
                    "applianceId": appliance_id,
                    "property": "connectionState",
                    "value": "connected",
                }
            )
            await hass.async_block_till_done()

        assert hass.states.get("binary_sensor.dish_washer_connection_state").state == STATE_ON
        assert hass.states.get("sensor.dish_washer_appliance_state").state != STATE_UNAVAILABLE
        assert caplog.text.count(f"Appliance {appliance_id} is back online") == 1
