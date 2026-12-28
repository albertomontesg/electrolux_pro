"""Climate tests of Electrolux integration."""

from collections.abc import Generator
from typing import Any
from unittest.mock import AsyncMock, call, patch

import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    snapshot_platform,
)
from syrupy.assertion import SnapshotAssertion

from custom_components.electrolux_pro.climate import (
    AC_FAN_SPEED_CONVERTER,
    AC_MODE_CONVERTER,
    DAM_AC_FAN_SPEED_CONVERTER,
    DAM_AC_MODE_CONVERTER,
)
from homeassistant.components.climate import (
    DOMAIN as CLIMATE_DOMAIN,
    FAN_AUTO,
    FAN_HIGH,
    FAN_LOW,
    FAN_MEDIUM,
    HVACMode,
)
from homeassistant.const import ATTR_ENTITY_ID, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from . import get_appliance_id, merge_dict_recursive, setup_integration


@pytest.fixture(autouse=True)
def override_platforms() -> Generator[None]:
    """Override PLATFORMS."""
    with patch("custom_components.electrolux_pro.PLATFORMS", [Platform.CLIMATE]):
        yield


@pytest.mark.usefixtures("appliances")
async def test_climate(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test states of the climate."""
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
        # set temperature command tests
        (
            "electrolux_ac",
            "climate.air_conditioner",
            {},
            "set_temperature",
            {"temperature": 20},
            [{"targetTemperatureC": 20}],
        ),
        (
            "electrolux_ac",
            "climate.air_conditioner",
            {"temperatureRepresentation": "FAHRENHEIT", "targetTemperatureF": 70},
            "set_temperature",
            {"temperature": 26.6},
            [{"targetTemperatureF": 80.0}],
        ),
        (
            "electrolux_dam_ac",
            "climate.portable_air_conditioner",
            {},
            "set_temperature",
            {"temperature": 20},
            [{"airConditioner": {"targetTemperature": 20}}],
        ),
        # turn on/off command tests
        (
            "electrolux_ac",
            "climate.air_conditioner",
            {},
            "turn_on",
            {},
            [{"executeCommand": "ON"}],
        ),
        (
            "electrolux_ac",
            "climate.air_conditioner",
            {},
            "turn_off",
            {},
            [{"executeCommand": "OFF"}],
        ),
        (
            "electrolux_dam_ac",
            "climate.portable_air_conditioner",
            {},
            "turn_on",
            {},
            [{"airConditioner": {"executeCommand": "on"}}],
        ),
        (
            "electrolux_dam_ac",
            "climate.portable_air_conditioner",
            {},
            "turn_off",
            {},
            [{"airConditioner": {"executeCommand": "off"}}],
        ),
        # set HVAC mode command tests
        (
            "electrolux_ac",
            "climate.air_conditioner",
            {"applianceState": "RUNNING", "mode": "COOL"},
            "set_hvac_mode",
            {"hvac_mode": HVACMode.COOL},
            [],
        ),
        (
            "electrolux_ac",
            "climate.air_conditioner",
            {"applianceState": "RUNNING"},
            "set_hvac_mode",
            {"hvac_mode": HVACMode.COOL},
            [{"mode": "COOL"}],
        ),
        (
            "electrolux_ac",
            "climate.air_conditioner",
            {"applianceState": "RUNNING"},
            "set_hvac_mode",
            {"hvac_mode": HVACMode.FAN_ONLY},
            [{"mode": "FANONLY"}],
        ),
        (
            "electrolux_ac",
            "climate.air_conditioner",
            {"applianceState": "RUNNING"},
            "set_hvac_mode",
            {"hvac_mode": HVACMode.OFF},
            [{"executeCommand": "OFF"}],
        ),
        (
            "electrolux_dam_ac",
            "climate.portable_air_conditioner",
            {"airConditioner": {"applianceState": "running", "mode": "cool"}},
            "set_hvac_mode",
            {"hvac_mode": HVACMode.COOL},
            [],
        ),
        (
            "electrolux_dam_ac",
            "climate.portable_air_conditioner",
            {"airConditioner": {"applianceState": "running", "mode": "dry"}},
            "set_hvac_mode",
            {"hvac_mode": HVACMode.COOL},
            [{"airConditioner": {"mode": "cool"}}],
        ),
        (
            "electrolux_dam_ac",
            "climate.portable_air_conditioner",
            {"airConditioner": {"applianceState": "running"}},
            "set_hvac_mode",
            {"hvac_mode": HVACMode.AUTO},
            [{"airConditioner": {"mode": "auto"}}],
        ),
        (
            "electrolux_dam_ac",
            "climate.portable_air_conditioner",
            {"airConditioner": {"applianceState": "running"}},
            "set_hvac_mode",
            {"hvac_mode": HVACMode.DRY},
            [{"airConditioner": {"mode": "dry"}}],
        ),
        (
            "electrolux_dam_ac",
            "climate.portable_air_conditioner",
            {"airConditioner": {"applianceState": "running"}},
            "set_hvac_mode",
            {"hvac_mode": HVACMode.FAN_ONLY},
            [{"airConditioner": {"mode": "fanOnly"}}],
        ),
        (
            "electrolux_dam_ac",
            "climate.portable_air_conditioner",
            {"airConditioner": {"applianceState": "running"}},
            "set_hvac_mode",
            {"hvac_mode": HVACMode.OFF},
            [{"airConditioner": {"executeCommand": "off"}}],
        ),
        # set HVAC mode while appliance off command tests
        (
            "electrolux_ac",
            "climate.air_conditioner",
            {"applianceState": "OFF"},
            "set_hvac_mode",
            {"hvac_mode": HVACMode.COOL},
            [{"executeCommand": "ON", "mode": "COOL"}],
        ),
        (
            "electrolux_dam_ac",
            "climate.portable_air_conditioner",
            {"airConditioner": {"applianceState": "off", "mode": None}},
            "set_hvac_mode",
            {"hvac_mode": HVACMode.COOL},
            [{"airConditioner": {"executeCommand": "on", "mode": "cool"}}],
        ),
        # set fan mode command tests
        (
            "electrolux_ac",
            "climate.air_conditioner",
            {"applianceState": "RUNNING"},
            "set_fan_mode",
            {"fan_mode": FAN_LOW},
            [{"fanSpeedSetting": "LOW"}],
        ),
        (
            "electrolux_ac",
            "climate.air_conditioner",
            {"applianceState": "RUNNING"},
            "set_fan_mode",
            {"fan_mode": FAN_MEDIUM},
            [{"fanSpeedSetting": "MIDDLE"}],
        ),
        (
            "electrolux_ac",
            "climate.air_conditioner",
            {"applianceState": "RUNNING"},
            "set_fan_mode",
            {"fan_mode": FAN_HIGH},
            [{"fanSpeedSetting": "HIGH"}],
        ),
        (
            "electrolux_ac",
            "climate.air_conditioner",
            {"applianceState": "RUNNING"},
            "set_fan_mode",
            {"fan_mode": FAN_AUTO},
            [{"fanSpeedSetting": "AUTO"}],
        ),
        (
            "electrolux_dam_ac",
            "climate.portable_air_conditioner",
            {"airConditioner": {"applianceState": "running"}},
            "set_fan_mode",
            {"fan_mode": FAN_LOW},
            [{"airConditioner": {"fanMode": "low"}}],
        ),
        (
            "electrolux_dam_ac",
            "climate.portable_air_conditioner",
            {"airConditioner": {"applianceState": "running"}},
            "set_fan_mode",
            {"fan_mode": FAN_MEDIUM},
            [{"airConditioner": {"fanMode": "medium"}}],
        ),
        (
            "electrolux_dam_ac",
            "climate.portable_air_conditioner",
            {"airConditioner": {"applianceState": "running"}},
            "set_fan_mode",
            {"fan_mode": FAN_HIGH},
            [{"airConditioner": {"fanMode": "high"}}],
        ),
        (
            "electrolux_dam_ac",
            "climate.portable_air_conditioner",
            {"airConditioner": {"applianceState": "running"}},
            "set_fan_mode",
            {"fan_mode": FAN_AUTO},
            [{"airConditioner": {"fanMode": "auto"}}],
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
    """Test climate set temperature command."""

    appliance_id = get_appliance_id(appliance_fixture)

    state = await appliances.get_appliance_state(appliance_id)
    state.properties["reported"] = merge_dict_recursive(
        state.properties["reported"], appliance_state
    )

    appliances.get_appliance_state.side_effect = None
    appliances.get_appliance_state.return_value = state

    await setup_integration(hass, mock_config_entry)

    await hass.services.async_call(
        CLIMATE_DOMAIN,
        service,
        {ATTR_ENTITY_ID: entity_id} | data,
        blocking=True,
    )
    assert appliances.send_command.mock_calls == [
        call(appliance_id, command) for command in commands
    ]


def test_climate_converters_none_values() -> None:
    """Test climate mode and fan speed converters handle None cleanly."""
    for converter in (
        AC_MODE_CONVERTER,
        DAM_AC_MODE_CONVERTER,
        AC_FAN_SPEED_CONVERTER,
        DAM_AC_FAN_SPEED_CONVERTER,
    ):
        assert converter.map_to_string(None) is None
        assert converter.map_from_string(None) is None
