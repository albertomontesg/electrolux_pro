"""Switch tests of Electrolux integration."""

from collections.abc import Generator
from typing import Any
from unittest.mock import AsyncMock, call, patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, snapshot_platform
from syrupy.assertion import SnapshotAssertion

from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN
from homeassistant.const import Platform, ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er

from . import get_appliance_id, merge_dict_recursive, setup_integration


@pytest.fixture(autouse=True)
def override_platforms() -> Generator[None]:
    """Override PLATFORMS."""
    with patch("custom_components.electrolux_pro.PLATFORMS", [Platform.SWITCH]):
        yield


@pytest.mark.usefixtures("appliances")
async def test_switch(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test states of the switch."""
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
        # child lock command tests
        (
            "peacock_hob",
            "switch.peacock_hob_child_lock",
            {},
            "turn_on",
            {},
            [{"childLock": True}],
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
    """Test switch commands."""

    appliance_id = get_appliance_id(appliance_fixture)

    state = await appliances.get_appliance_state(appliance_id)
    state.properties["reported"] = merge_dict_recursive(
        state.properties["reported"], appliance_state
    )

    appliances.get_appliance_state.side_effect = None
    appliances.get_appliance_state.return_value = state

    await setup_integration(hass, mock_config_entry)

    await hass.services.async_call(
        SWITCH_DOMAIN,
        service,
        {ATTR_ENTITY_ID: entity_id} | data,
        blocking=True,
    )
    assert appliances.send_command.mock_calls == [
        call(appliance_id, command) for command in commands
    ]


@pytest.mark.parametrize(
    (
        "appliance_fixture",
        "entity_id",
        "appliance_state",
        "service",
        "data",
        "error_reason",
    ),
    [
        # child lock command error tests
        (
            "peacock_hob",
            "switch.peacock_hob_child_lock",
            {"remoteControl": "DISABLED"},
            "turn_on",
            {},
            "remote_control_disabled",
        ),
        (
            "peacock_hob",
            "switch.peacock_hob_child_lock",
            {"childLock": True},
            "turn_off",
            {},
            "unsupported_operation",
        ),
    ],
)
async def test_command_errors(
    hass: HomeAssistant,
    appliances: AsyncMock,
    appliance_fixture: str,
    mock_config_entry: MockConfigEntry,
    entity_id: str,
    appliance_state: dict[str, Any],
    service: str,
    data: dict[str, Any],
    error_reason: str,
) -> None:
    """Test switch commands."""

    appliance_id = get_appliance_id(appliance_fixture)

    state = await appliances.get_appliance_state(appliance_id)
    state.properties["reported"] = merge_dict_recursive(
        state.properties["reported"], appliance_state
    )

    appliances.get_appliance_state.side_effect = None
    appliances.get_appliance_state.return_value = state

    await setup_integration(hass, mock_config_entry)

    with pytest.raises(ServiceValidationError) as exc_info:
        await hass.services.async_call(
            SWITCH_DOMAIN,
            service,
            {ATTR_ENTITY_ID: entity_id} | data,
            blocking=True,
        )
    assert exc_info.value.translation_key == error_reason
    appliances.send_command.assert_not_called()


@pytest.mark.parametrize("appliance_fixture", ["tumble_dryer"])
async def test_dryer_power_and_extended_switches(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test switch.dryer_power (turn_on/turn_off) and extended TD switches."""
    appliance_id = get_appliance_id("tumble_dryer")
    app_data = (await appliances.get_appliance_data())[0]
    app_data.details.capabilities["executeCommand"]["values"]["ON"] = {}
    app_data.details.capabilities["executeCommand"]["values"]["OFF"] = {}
    app_data.details.capabilities["uiLockMode"]["access"] = "readwrite"
    app_data.details.capabilities["networkInterfaceAlwaysOn"] = {
        "access": "readwrite",
        "type": "string",
    }

    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"]["remoteControl"] = "ENABLED"
    state.properties["reported"]["applianceState"] = "READY_TO_START"
    state.properties["reported"]["uiLockMode"] = False
    state.properties["reported"]["networkInterfaceAlwaysOn"] = "ON"
    state.properties["reported"]["userSelections"].update(
        {
            "tDEconomy_Eco": True,
            "tDEconomy_Night": False,
            "tDEconomy_Quick": False,
            "reversePlus": True,
        }
    )

    await setup_integration(hass, mock_config_entry)

    assert hass.states.get("switch.dryer_power").state == "on"
    assert hass.states.get("switch.dryer_eco_mode").state == "on"
    assert hass.states.get("switch.dryer_night_mode").state == "off"
    assert hass.states.get("switch.dryer_quick_mode").state == "off"
    assert hass.states.get("switch.dryer_reverse_plus").state == "on"
    assert hass.states.get("switch.dryer_child_lock").state == "off"
    assert hass.states.get("switch.dryer_network_always_on").state == "on"

    await hass.services.async_call(
        SWITCH_DOMAIN, "turn_off", {ATTR_ENTITY_ID: "switch.dryer_power"}, blocking=True
    )
    await hass.services.async_call(
        SWITCH_DOMAIN, "turn_on", {ATTR_ENTITY_ID: "switch.dryer_power"}, blocking=True
    )
    await hass.services.async_call(
        SWITCH_DOMAIN, "turn_on", {ATTR_ENTITY_ID: "switch.dryer_night_mode"}, blocking=True
    )
    await hass.services.async_call(
        SWITCH_DOMAIN, "turn_on", {ATTR_ENTITY_ID: "switch.dryer_child_lock"}, blocking=True
    )

    assert appliances.send_command.mock_calls == [
        call(appliance_id, {"executeCommand": "OFF"}),
        call(appliance_id, {"executeCommand": "ON"}),
        call(appliance_id, {"userSelections": {"tDEconomy_Night": True}}),
        call(appliance_id, {"uiLockMode": True}),
    ]


@pytest.mark.parametrize("appliance_fixture", ["dish_washer"])
async def test_dishwasher_extended_switches(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test extended DW primary and config switches."""
    appliance_id = get_appliance_id("dish_washer")
    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"]["remoteControl"] = "ENABLED"
    state.properties["reported"]["keyTone"] = True
    state.properties["reported"]["userSelections"].update(
        {
            "autoDoorOpener": True,
            "xtraDryOption": False,
            "extraPowerOption": True,
            "extraSilentOption": False,
            "glassCareOption": True,
            "oneRackOption": False,
            "sanitizeOption": True,
            "sprayZoneOption": False,
            "zoneCleanOption": True,
        }
    )

    await setup_integration(hass, mock_config_entry)

    assert hass.states.get("switch.dish_washer_auto_door_opener").state == "on"
    assert hass.states.get("switch.dish_washer_extra_dry").state == "off"
    assert hass.states.get("switch.dish_washer_extra_power").state == "on"
    assert hass.states.get("switch.dish_washer_extra_silent").state == "off"
    assert hass.states.get("switch.dish_washer_glass_care").state == "on"
    assert hass.states.get("switch.dish_washer_one_rack").state == "off"
    assert hass.states.get("switch.dish_washer_sanitize").state == "on"
    assert hass.states.get("switch.dish_washer_spray_zone").state == "off"
    assert hass.states.get("switch.dish_washer_zone_clean").state == "on"
    assert hass.states.get("switch.dish_washer_key_tone").state == "on"

    await hass.services.async_call(
        SWITCH_DOMAIN, "turn_on", {ATTR_ENTITY_ID: "switch.dish_washer_extra_dry"}, blocking=True
    )
    await hass.services.async_call(
        SWITCH_DOMAIN, "turn_off", {ATTR_ENTITY_ID: "switch.dish_washer_key_tone"}, blocking=True
    )
    assert appliances.send_command.mock_calls == [
        call(appliance_id, {"userSelections": {"xtraDryOption": True}}),
        call(appliance_id, {"keyTone": False}),
    ]


@pytest.mark.parametrize("appliance_fixture", ["supex_structured_oven"])
async def test_so_child_lock_switch(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test SO child_lock switch."""
    appliance_id = get_appliance_id("supex_structured_oven")
    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"]["remoteControl"] = "ENABLED"
    state.properties["reported"]["childLock"] = False

    await setup_integration(hass, mock_config_entry)

    assert hass.states.get("switch.supex_oven_child_lock").state == "off"
    await hass.services.async_call(
        SWITCH_DOMAIN, "turn_on", {ATTR_ENTITY_ID: "switch.supex_oven_child_lock"}, blocking=True
    )
    assert appliances.send_command.mock_calls == [
        call(appliance_id, {"childLock": True})
    ]


@pytest.mark.parametrize("appliance_fixture", ["tumble_dryer"])
async def test_dryer_power_and_extended_switches(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test switch.dryer_power and TD extended switches send expected commands."""
    appliance_id = get_appliance_id("tumble_dryer")
    app_data = appliances.get_appliance_data.return_value[0]
    app_data.details.capabilities["executeCommand"] = {
        "access": "write",
        "type": "string",
        "values": {"ON": {}, "OFF": {}, "START": {}, "STOPRESET": {}},
    }
    app_data.details.capabilities["uiLockMode"] = {
        "access": "readwrite",
        "type": "boolean",
    }
    app_data.details.capabilities["networkInterfaceAlwaysOn"] = {
        "access": "readwrite",
        "type": "string",
        "values": {"ON": {}, "OFF": {}},
    }
    for key in ("tDEconomy_Eco", "tDEconomy_Night", "tDEconomy_Quick", "reversePlus"):
        app_data.details.capabilities[f"userSelections/{key}"] = {
            "access": "readwrite",
            "type": "boolean",
        }

    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"]["applianceState"] = "READY_TO_START"
    state.properties["reported"]["remoteControl"] = "ENABLED"
    state.properties["reported"]["uiLockMode"] = False
    state.properties["reported"]["networkInterfaceAlwaysOn"] = "ON"
    state.properties["reported"]["userSelections"]["tDEconomy_Eco"] = True
    state.properties["reported"]["userSelections"]["tDEconomy_Night"] = False
    state.properties["reported"]["userSelections"]["tDEconomy_Quick"] = False
    state.properties["reported"]["userSelections"]["reversePlus"] = True

    await setup_integration(hass, mock_config_entry)

    assert hass.states.get("switch.dryer_power").state == "on"
    assert hass.states.get("switch.dryer_eco_mode").state == "on"
    assert hass.states.get("switch.dryer_night_mode").state == "off"
    assert hass.states.get("switch.dryer_child_lock").state == "off"
    assert hass.states.get("switch.dryer_network_always_on").state == "on"

    await hass.services.async_call(
        SWITCH_DOMAIN, "turn_off", {ATTR_ENTITY_ID: "switch.dryer_power"}, blocking=True
    )
    await hass.services.async_call(
        SWITCH_DOMAIN, "turn_on", {ATTR_ENTITY_ID: "switch.dryer_power"}, blocking=True
    )
    await hass.services.async_call(
        SWITCH_DOMAIN, "turn_on", {ATTR_ENTITY_ID: "switch.dryer_child_lock"}, blocking=True
    )
    await hass.services.async_call(
        SWITCH_DOMAIN, "turn_off", {ATTR_ENTITY_ID: "switch.dryer_eco_mode"}, blocking=True
    )
    assert appliances.send_command.mock_calls == [
        call(appliance_id, {"executeCommand": "OFF"}),
        call(appliance_id, {"executeCommand": "ON"}),
        call(appliance_id, {"uiLockMode": True}),
        call(appliance_id, {"userSelections": {"tDEconomy_Eco": False}}),
    ]


@pytest.mark.parametrize("appliance_fixture", ["dish_washer"])
async def test_dishwasher_extended_switches(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test DW extended option & key_tone switches."""
    appliance_id = get_appliance_id("dish_washer")
    app_data = appliances.get_appliance_data.return_value[0]
    for key in (
        "autoDoorOpener",
        "xtraDryOption",
        "extraPowerOption",
        "extraSilentOption",
        "glassCareOption",
        "oneRackOption",
        "sanitizeOption",
        "sprayZoneOption",
        "zoneCleanOption",
    ):
        app_data.details.capabilities[f"userSelections/{key}"] = {
            "access": "readwrite",
            "type": "boolean",
        }
    app_data.details.capabilities["keyTone"] = {"access": "readwrite", "type": "boolean"}

    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"]["remoteControl"] = "ENABLED"
    state.properties["reported"]["keyTone"] = True
    state.properties["reported"]["userSelections"]["autoDoorOpener"] = True
    state.properties["reported"]["userSelections"]["xtraDryOption"] = False
    state.properties["reported"]["userSelections"]["sanitizeOption"] = True

    await setup_integration(hass, mock_config_entry)

    assert hass.states.get("switch.dish_washer_auto_door_opener").state == "on"
    assert hass.states.get("switch.dish_washer_extra_dry").state == "off"
    assert hass.states.get("switch.dish_washer_sanitize").state == "on"
    assert hass.states.get("switch.dish_washer_key_tone").state == "on"

    await hass.services.async_call(
        SWITCH_DOMAIN,
        "turn_on",
        {ATTR_ENTITY_ID: "switch.dish_washer_extra_dry"},
        blocking=True,
    )
    await hass.services.async_call(
        SWITCH_DOMAIN,
        "turn_off",
        {ATTR_ENTITY_ID: "switch.dish_washer_key_tone"},
        blocking=True,
    )
    assert appliances.send_command.mock_calls == [
        call(appliance_id, {"userSelections": {"xtraDryOption": True}}),
        call(appliance_id, {"keyTone": False}),
    ]


@pytest.mark.parametrize("appliance_fixture", ["supex_structured_oven"])
async def test_so_child_lock_switch(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test SO child_lock switch."""
    appliance_id = get_appliance_id("supex_structured_oven")
    app_data = appliances.get_appliance_data.return_value[0]
    app_data.details.capabilities["childLock"] = {
        "access": "readwrite",
        "type": "boolean",
    }
    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"]["remoteControl"] = "ENABLED"
    state.properties["reported"]["childLock"] = False

    await setup_integration(hass, mock_config_entry)

    assert hass.states.get("switch.supex_oven_child_lock").state == "off"
    await hass.services.async_call(
        SWITCH_DOMAIN,
        "turn_on",
        {ATTR_ENTITY_ID: "switch.supex_oven_child_lock"},
        blocking=True,
    )
    await hass.services.async_call(
        SWITCH_DOMAIN,
        "turn_off",
        {ATTR_ENTITY_ID: "switch.supex_oven_child_lock"},
        blocking=True,
    )
    assert appliances.send_command.mock_calls == [
        call(appliance_id, {"childLock": True}),
        call(appliance_id, {"childLock": False}),
    ]


@pytest.mark.parametrize("appliance_fixture", ["tumble_dryer"])
async def test_dryer_power_and_extended_switches(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test consolidated switch.dryer_power and extended TD switches."""
    appliance_id = get_appliance_id("tumble_dryer")
    app_data = appliances.get_appliance_data.return_value[0]
    app_data.details.capabilities["executeCommand"]["values"]["ON"] = {}
    app_data.details.capabilities["executeCommand"]["values"]["OFF"] = {}
    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"]["remoteControl"] = "ENABLED"
    state.properties["reported"]["applianceState"] = "READY_TO_START"
    state.properties["reported"]["userSelections"]["tDEconomy_Eco"] = True
    state.properties["reported"]["userSelections"]["tDEconomy_Night"] = False
    state.properties["reported"]["userSelections"]["tDEconomy_Quick"] = False
    state.properties["reported"]["userSelections"]["reversePlus"] = True
    state.properties["reported"]["networkInterfaceAlwaysOn"] = "ON"

    await setup_integration(hass, mock_config_entry)

    assert hass.states.get("switch.dryer_power").state == "on"
    assert hass.states.get("switch.dryer_eco_mode").state == "on"
    assert hass.states.get("switch.dryer_reverse_plus").state == "on"
    assert hass.states.get("switch.dryer_network_always_on").state == "on"

    await hass.services.async_call(
        SWITCH_DOMAIN,
        "turn_off",
        {ATTR_ENTITY_ID: "switch.dryer_power"},
        blocking=True,
    )
    await hass.services.async_call(
        SWITCH_DOMAIN,
        "turn_on",
        {ATTR_ENTITY_ID: "switch.dryer_power"},
        blocking=True,
    )
    await hass.services.async_call(
        SWITCH_DOMAIN,
        "turn_off",
        {ATTR_ENTITY_ID: "switch.dryer_eco_mode"},
        blocking=True,
    )
    assert appliances.send_command.mock_calls == [
        call(appliance_id, {"executeCommand": "OFF"}),
        call(appliance_id, {"executeCommand": "ON"}),
        call(appliance_id, {"userSelections": {"tDEconomy_Eco": False}}),
    ]


@pytest.mark.parametrize("appliance_fixture", ["dish_washer"])
async def test_dishwasher_extended_switches(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test extended DW primary and config switches."""
    appliance_id = get_appliance_id("dish_washer")
    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"]["remoteControl"] = "ENABLED"
    state.properties["reported"]["userSelections"].update(
        {
            "autoDoorOpener": True,
            "xtraDryOption": False,
            "extraPowerOption": True,
            "extraSilentOption": False,
            "glassCareOption": True,
            "oneRackOption": False,
            "sanitizeOption": True,
            "sprayZoneOption": False,
            "zoneCleanOption": True,
        }
    )
    state.properties["reported"]["keyTone"] = True

    await setup_integration(hass, mock_config_entry)

    assert hass.states.get("switch.dish_washer_auto_door_opener").state == "on"
    assert hass.states.get("switch.dish_washer_extra_dry").state == "off"
    assert hass.states.get("switch.dish_washer_sanitize").state == "on"
    assert hass.states.get("switch.dish_washer_key_tone").state == "on"

    await hass.services.async_call(
        SWITCH_DOMAIN,
        "turn_on",
        {ATTR_ENTITY_ID: "switch.dish_washer_extra_dry"},
        blocking=True,
    )
    await hass.services.async_call(
        SWITCH_DOMAIN,
        "turn_off",
        {ATTR_ENTITY_ID: "switch.dish_washer_key_tone"},
        blocking=True,
    )
    assert appliances.send_command.mock_calls == [
        call(appliance_id, {"userSelections": {"xtraDryOption": True}}),
        call(appliance_id, {"keyTone": False}),
    ]


@pytest.mark.parametrize("appliance_fixture", ["supex_structured_oven"])
async def test_so_child_lock_switch(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test SO child_lock switch."""
    appliance_id = get_appliance_id("supex_structured_oven")
    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"]["remoteControl"] = "ENABLED"
    state.properties["reported"]["childLock"] = False

    await setup_integration(hass, mock_config_entry)

    assert hass.states.get("switch.supex_oven_child_lock").state == "off"
    await hass.services.async_call(
        SWITCH_DOMAIN,
        "turn_on",
        {ATTR_ENTITY_ID: "switch.supex_oven_child_lock"},
        blocking=True,
    )
    assert appliances.send_command.mock_calls == [
        call(appliance_id, {"childLock": True})
    ]
