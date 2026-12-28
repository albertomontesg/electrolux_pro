"""Number tests of Electrolux integration."""

from collections.abc import Generator
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, snapshot_platform
from syrupy.assertion import SnapshotAssertion

from homeassistant.components.number import (
    DOMAIN as NUMBER_DOMAIN,
    NumberEntityCapabilityAttribute,
)
from homeassistant.const import Platform, ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from . import (
    get_appliance_id,
    load_appliance,
    merge_dict_recursive,
    setup_integration,
)


@pytest.fixture(autouse=True)
def override_platforms() -> Generator[None]:
    """Override PLATFORMS."""
    with patch("custom_components.electrolux_pro.PLATFORMS", [Platform.NUMBER]):
        yield


@pytest.mark.usefixtures("appliances")
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_number(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test states of the number entity."""
    await setup_integration(hass, mock_config_entry)
    await snapshot_platform(hass, entity_registry, snapshot, mock_config_entry.entry_id)


@pytest.mark.parametrize(
    ("appliance_fixture", "temp_unit", "entity_id", "command_value", "command_payload"),
    [
        (
            "fenix_oven",
            "CELSIUS",
            "number.fenix_target_temperature",
            90.0,
            {"targetTemperatureC": 90.0},
        ),
        (
            "fenix_oven",
            "CELSIUS",
            "number.fenix_target_temperature",
            91.0,
            {"targetTemperatureC": 90.0},
        ),
        (
            "supex_structured_oven",
            "CELSIUS",
            "number.supex_oven_upper_cavity_target_temperature",
            90.0,
            {"upperOven": {"targetTemperatureC": 90.0}},
        ),
        (
            "supex_structured_oven",
            "CELSIUS",
            "number.supex_oven_upper_cavity_target_temperature",
            91.0,
            {"upperOven": {"targetTemperatureC": 90.0}},
        ),
        (
            "supex_structured_oven",
            "FAHRENHEIT",
            "number.supex_oven_upper_cavity_target_temperature",
            91.0,  # Value in Home Assistant is always Celsius, even if native value of number entity is Fahrenheit
            {"upperOven": {"targetTemperatureF": 195.0}},
        ),
        (
            "supex_structured_oven",
            "FAHRENHEIT",
            "number.supex_oven_upper_cavity_target_temperature",
            92.0,  # Value in Home Assistant is always Celsius, even if native value of number entity is Fahrenheit
            {"upperOven": {"targetTemperatureF": 200.0}},
        ),
        (
            "ayran_fridge",
            "CELSIUS",
            "number.ayran_freezer_target_temperature",
            -20.0,
            {"freezer": {"targetTemperatureC": -20.0}},
        ),
        (
            "ayran_fridge",
            "CELSIUS",
            "number.ayran_freezer_target_temperature",
            -19.1,
            {"freezer": {"targetTemperatureC": -20.0}},
        ),
        (
            "ayran_fridge",
            "CELSIUS",
            "number.ayran_fridge_target_temperature",
            4.0,
            {"fridge": {"targetTemperatureC": 4.0}},
        ),
        (
            "ayran_fridge",
            "CELSIUS",
            "number.ayran_fridge_target_temperature",
            4.4,
            {"fridge": {"targetTemperatureC": 4.0}},
        ),
    ],
)
async def test_set_value_temperature(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
    appliance_fixture: str,
    temp_unit: str,
    entity_id: str,
    command_value: float,
    command_payload: dict[str, Any],
) -> None:
    """Test states of the number entity."""

    appliance_id = load_appliance(appliance_fixture).applianceId

    appliance_state = await appliances.get_appliance_state(appliance_id)
    appliance_state.connectionState = "connected"
    appliance_state.properties["reported"]["temperatureRepresentation"] = temp_unit

    appliances.get_appliance_state.side_effect = None
    appliances.get_appliance_state.return_value = appliance_state

    await setup_integration(hass, mock_config_entry)

    appliance_id = load_appliance(appliance_fixture).applianceId

    await hass.services.async_call(
        NUMBER_DOMAIN,
        "set_value",
        {ATTR_ENTITY_ID: entity_id, "value": command_value},
        blocking=True,
    )
    appliances.send_command.assert_called_once_with(
        appliance_id,
        command_payload,
    )


@pytest.mark.parametrize(
    ("appliance_fixture", "reported_program", "entity_id", "fixed_temperature"),
    [
        pytest.param(
            "fenix_oven",
            {"program": "KEEP_WARM"},
            "number.fenix_target_temperature",
            50.0,
            id="oven",
        ),
        pytest.param(
            "supex_structured_oven",
            {"upperOven": {"program": "STEAM_CLEAN_LIGHT"}},
            "number.supex_oven_upper_cavity_target_temperature",
            70.0,
            id="structured_oven",
        ),
    ],
)
async def test_fixed_temperature_program_at_startup(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
    appliance_fixture: str,
    reported_program: dict[str, Any],
    entity_id: str,
    fixed_temperature: float,
) -> None:
    """Test starting with a fixed temperature program, which reports a step of 0."""
    appliance_id = load_appliance(appliance_fixture).applianceId

    appliance_state = await appliances.get_appliance_state(appliance_id)
    appliance_state.properties["reported"] = merge_dict_recursive(
        appliance_state.properties["reported"], reported_program
    )

    appliances.get_appliance_state.side_effect = None
    appliances.get_appliance_state.return_value = appliance_state

    await setup_integration(hass, mock_config_entry)

    state = hass.states.get(entity_id)
    assert state is not None
    assert state.attributes[NumberEntityCapabilityAttribute.MIN] == fixed_temperature
    assert state.attributes[NumberEntityCapabilityAttribute.MAX] == fixed_temperature
    # No valid step has been reported yet, so the default step is kept
    assert state.attributes[NumberEntityCapabilityAttribute.STEP] == 1.0


@pytest.mark.parametrize(
    (
        "appliance_fixture",
        "reported_program",
        "program_property",
        "fixed_program",
        "entity_id",
        "fixed_temperature",
    ),
    [
        pytest.param(
            "fenix_oven",
            {"program": "TRUE_FAN"},
            "program",
            "KEEP_WARM",
            "number.fenix_target_temperature",
            50.0,
            id="oven",
        ),
        pytest.param(
            "supex_structured_oven",
            {"upperOven": {"program": "TRUE_FAN"}},
            "upperOven/program",
            "STEAM_CLEAN_LIGHT",
            "number.supex_oven_upper_cavity_target_temperature",
            70.0,
            id="structured_oven",
        ),
    ],
)
async def test_switch_to_fixed_temperature_program(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
    appliance_fixture: str,
    reported_program: dict[str, Any],
    program_property: str,
    fixed_program: str,
    entity_id: str,
    fixed_temperature: float,
) -> None:
    """Test the last valid step is kept when switching to a fixed temperature program."""
    appliance_id = load_appliance(appliance_fixture).applianceId

    appliance_state = await appliances.get_appliance_state(appliance_id)
    appliance_state.properties["reported"] = merge_dict_recursive(
        appliance_state.properties["reported"], reported_program
    )

    appliances.get_appliance_state.side_effect = None
    appliances.get_appliance_state.return_value = appliance_state

    await setup_integration(hass, mock_config_entry)

    state = hass.states.get(entity_id)
    assert state is not None
    assert state.attributes[NumberEntityCapabilityAttribute.STEP] == 5.0

    handle_event = appliances.add_listener.call_args.args[1]
    handle_event(
        {
            "applianceId": appliance_id,
            "property": program_property,
            "value": fixed_program,
        }
    )
    await hass.async_block_till_done()

    state = hass.states.get(entity_id)
    assert state is not None
    assert state.attributes[NumberEntityCapabilityAttribute.MIN] == fixed_temperature
    assert state.attributes[NumberEntityCapabilityAttribute.MAX] == fixed_temperature
    assert state.attributes[NumberEntityCapabilityAttribute.STEP] == 5.0


@pytest.mark.parametrize("appliance_fixture", ["tumble_dryer"])
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_td_extended_numbers_and_timed_drying_lock(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test TD extended numbers including timed_drying unavailable when min == max."""
    appliance_id = get_appliance_id("tumble_dryer")
    app_data = (await appliances.get_appliance_data())[0]
    app_data.details.capabilities["userSelections/antiCreaseValue"] = {
        "min": 0,
        "max": 120,
        "step": 30,
        "access": "readwrite",
    }
    app_data.details.capabilities["userSelections/dryingTime"] = {
        "min": 0,
        "max": 0,
        "step": 10,
        "access": "readwrite",
    }
    app_data.details.capabilities["startTime"] = {
        "min": 0,
        "max": 72000,
        "step": 1800,
        "access": "readwrite",
    }
    app_data.details.capabilities["stopTime"] = {
        "min": 0,
        "max": 72000,
        "step": 1800,
        "access": "readwrite",
    }
    app_data.details.capabilities["userSelections/memoryId"] = {
        "min": 0,
        "max": 3,
        "step": 1,
        "access": "readwrite",
    }
    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"]["startTime"] = 3600
    state.properties["reported"]["stopTime"] = 7200
    state.properties["reported"]["userSelections"].update(
        {"antiCreaseValue": 60, "dryingTime": 0, "memoryId": 1}
    )

    await setup_integration(hass, mock_config_entry)

    assert hass.states.get("number.dryer_anti_crease").state == "60"
    assert hass.states.get("number.dryer_timed_drying").state == "unavailable"
    assert hass.states.get("number.dryer_delayed_start").state == "3600"
    assert hass.states.get("number.dryer_finish_in").state == "7200"
    assert hass.states.get("number.dryer_memory_slot").state == "1"

    await hass.services.async_call(
        NUMBER_DOMAIN,
        "set_value",
        {ATTR_ENTITY_ID: "number.dryer_anti_crease", "value": 90},
        blocking=True,
    )
    appliances.send_command.assert_called_once_with(
        appliance_id, {"userSelections": {"antiCreaseValue": 90}}
    )


@pytest.mark.parametrize("appliance_fixture", ["dish_washer"])
async def test_dw_extended_numbers_clamps_negative_delayed_start(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test DW delayed_start clamps sentinel -1 to 0 and rinse_aid_level sets cleanly."""
    appliance_id = get_appliance_id("dish_washer")
    app_data = (await appliances.get_appliance_data())[0]
    app_data.details.capabilities["startTime"] = {
        "min": -1,
        "max": 86400,
        "step": 3600,
        "access": "readwrite",
    }
    app_data.details.capabilities["rinseAidLevel"] = {
        "min": 0,
        "max": 6,
        "step": 1,
        "access": "readwrite",
    }
    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"]["startTime"] = -1
    state.properties["reported"]["rinseAidLevel"] = 4

    await setup_integration(hass, mock_config_entry)

    delayed = hass.states.get("number.dish_washer_delayed_start")
    assert delayed is not None
    assert delayed.state == "0"
    assert delayed.attributes[NumberEntityCapabilityAttribute.MIN] == 0.0

    rinse = hass.states.get("number.dish_washer_rinse_aid_level")
    assert rinse is not None
    assert rinse.state == "4"
    await hass.services.async_call(
        NUMBER_DOMAIN,
        "set_value",
        {ATTR_ENTITY_ID: "number.dish_washer_rinse_aid_level", "value": 5},
        blocking=True,
    )
    appliances.send_command.assert_called_once_with(
        appliance_id, {"rinseAidLevel": 5}
    )


@pytest.mark.parametrize("appliance_fixture", ["supex_structured_oven"])
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_so_extended_numbers(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test SO target_duration, delayed_start, food probe target temp, sound_volume, reminder_time, local_time_offset."""
    appliance_id = get_appliance_id("supex_structured_oven")
    app_data = (await appliances.get_appliance_data())[0]
    app_data.details.capabilities["soundVolume"] = {"min": 0, "max": 4, "step": 1, "access": "readwrite"}
    app_data.details.capabilities["applianceLocalTimeOffset"] = {"min": -43200, "max": 50400, "step": 900, "access": "readwrite"}
    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"]["soundVolume"] = 3
    state.properties["reported"]["applianceLocalTimeOffset"] = 3600
    state.properties["reported"]["upperOven"]["targetDuration"] = 1800
    state.properties["reported"]["upperOven"]["startTime"] = 600
    state.properties["reported"]["upperOven"]["reminderTime"] = 300
    state.properties["reported"]["upperOven"]["targetFoodProbeTemperatureC"] = 68.0

    await setup_integration(hass, mock_config_entry)

    assert hass.states.get("number.supex_oven_sound_volume").state == "3"
    assert hass.states.get("number.supex_oven_local_time_offset").state == "3600"
    assert hass.states.get("number.supex_oven_upper_cavity_target_duration").state == "1800"
    assert hass.states.get("number.supex_oven_upper_cavity_delayed_start").state == "600"
    assert hass.states.get("number.supex_oven_upper_cavity_reminder_time").state == "300"
    assert hass.states.get("number.supex_oven_upper_cavity_target_food_probe_temperature").state == "68.0"

    await hass.services.async_call(
        NUMBER_DOMAIN,
        "set_value",
        {ATTR_ENTITY_ID: "number.supex_oven_sound_volume", "value": 2},
        blocking=True,
    )
    appliances.send_command.assert_called_once_with(appliance_id, {"soundVolume": 2})
