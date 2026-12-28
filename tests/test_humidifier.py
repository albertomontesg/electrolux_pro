"""Humidifier tests of Electrolux integration."""

from collections.abc import Generator
from typing import Any
from unittest.mock import AsyncMock, call, patch

import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    snapshot_platform,
)
from syrupy.assertion import SnapshotAssertion

from homeassistant.components.humidifier import DOMAIN as HUMIDIFIER_DOMAIN
from homeassistant.const import ATTR_ENTITY_ID, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from . import get_appliance_id, merge_dict_recursive, setup_integration


@pytest.fixture(autouse=True)
def override_platforms() -> Generator[None]:
    """Override PLATFORMS."""
    with patch("custom_components.electrolux_pro.PLATFORMS", [Platform.HUMIDIFIER]):
        yield


@pytest.mark.usefixtures("appliances")
async def test_humidifier(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test states of the humidifier."""
    await setup_integration(hass, mock_config_entry)
    await snapshot_platform(hass, entity_registry, snapshot, mock_config_entry.entry_id)


@pytest.mark.parametrize(
    (
        "appliance_fixture",
        "entity_id",
        "appliance_state",
        "service",
        "data",
        "commands",
    ),
    [
        # turn on/off command tests
        (
            "electrolux_dehumidifier",
            "humidifier.dehumidifier",
            {},
            "turn_on",
            {},
            [{"executeCommand": "ON"}],
        ),
        (
            "electrolux_dehumidifier",
            "humidifier.dehumidifier",
            {},
            "turn_off",
            {},
            [{"executeCommand": "OFF"}],
        ),
        # set humidity command tests
        (
            "electrolux_dehumidifier",
            "humidifier.dehumidifier",
            {"applianceState": "RUNNING"},
            "set_humidity",
            {"humidity": 35},
            [{"targetHumidity": 35}],
        ),
        (
            "electrolux_dehumidifier",
            "humidifier.dehumidifier",
            {"applianceState": "RUNNING"},
            "set_humidity",
            {"humidity": 45},
            [{"targetHumidity": 45}],
        ),
        (
            "electrolux_dehumidifier",
            "humidifier.dehumidifier",
            {"applianceState": "RUNNING"},
            "set_humidity",
            {"humidity": 85},
            [{"targetHumidity": 85}],
        ),
        # set mode command tests
        (
            "electrolux_dehumidifier",
            "humidifier.dehumidifier",
            {"applianceState": "RUNNING"},
            "set_mode",
            {"mode": "AUTO"},
            [{"mode": "AUTO"}],
        ),
        (
            "electrolux_dehumidifier",
            "humidifier.dehumidifier",
            {"applianceState": "RUNNING"},
            "set_mode",
            {"mode": "CONTINUOUS"},
            [{"mode": "CONTINUOUS"}],
        ),
        (
            "electrolux_dehumidifier",
            "humidifier.dehumidifier",
            {"applianceState": "RUNNING"},
            "set_mode",
            {"mode": "DRY"},
            [{"mode": "DRY"}],
        ),
        (
            "electrolux_dehumidifier",
            "humidifier.dehumidifier",
            {"applianceState": "RUNNING"},
            "set_mode",
            {"mode": "QUIET"},
            [{"mode": "QUIET"}],
        ),
    ],
)
async def test_commands(
    hass: HomeAssistant,
    appliances: AsyncMock,
    appliance_fixture: str,
    mock_config_entry: MockConfigEntry,
    entity_id: str,
    appliance_state: dict[str, Any],
    service: str,
    data: dict[str, Any],
    commands: list[dict[str, Any]],
) -> None:
    """Test fan commands."""

    appliance_id = get_appliance_id(appliance_fixture)

    state = await appliances.get_appliance_state(appliance_id)
    state.properties["reported"] = merge_dict_recursive(
        state.properties["reported"], appliance_state
    )

    appliances.get_appliance_state.side_effect = None
    appliances.get_appliance_state.return_value = state

    await setup_integration(hass, mock_config_entry)

    await hass.services.async_call(
        HUMIDIFIER_DOMAIN,
        service,
        {ATTR_ENTITY_ID: entity_id} | data,
        blocking=True,
    )
    assert appliances.send_command.mock_calls == [
        call(appliance_id, command) for command in commands
    ]


@pytest.mark.parametrize("appliance_fixture", ["electrolux_dehumidifier"])
async def test_humidifier_state_updates_via_coordinator(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test humidifier updates attributes dynamically on coordinator state changes."""
    appliance_id = get_appliance_id("electrolux_dehumidifier")
    await setup_integration(hass, mock_config_entry)
    coordinator = mock_config_entry.runtime_data.coordinators[appliance_id]

    state = await appliances.get_appliance_state(appliance_id)
    state.properties["reported"] = merge_dict_recursive(
        state.properties["reported"],
        {
            "applianceState": "OFF",
            "mode": "DRY",
            "sensorHumidity": 62,
            "targetHumidity": 50,
        },
    )
    coordinator.async_set_updated_data(state)
    await hass.async_block_till_done()

    ha_state = hass.states.get("humidifier.dehumidifier")
    assert ha_state is not None
    assert ha_state.state == "off"
    assert ha_state.attributes["mode"] == "DRY"
    assert ha_state.attributes["current_humidity"] == 62
    assert ha_state.attributes["humidity"] == 50

    # Simulate empty supported modes fallback
    entity_comp = hass.data["entity_components"][HUMIDIFIER_DOMAIN]
    hum_entity = entity_comp.get_entity("humidifier.dehumidifier")
    assert hum_entity is not None
    with patch.object(
        type(hum_entity._appliance_data), "get_supported_modes", return_value=None
    ):
        assert hum_entity._get_supported_modes() == []
    state.properties["reported"]["applianceState"] = "RUNNING"
    coordinator.async_set_updated_data(state)
    await hass.async_block_till_done()
    ha_state = hass.states.get("humidifier.dehumidifier")
    assert ha_state is not None
    assert ha_state.state == "on"
