"""Select tests of Electrolux integration."""

from collections.abc import Generator
from typing import Any
from unittest.mock import AsyncMock, call, patch

from electrolux_group_developer_sdk.client.client_exception import (
    ApplianceClientException,
)
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    snapshot_platform,
)
from syrupy.assertion import SnapshotAssertion

from homeassistant.components.select import DOMAIN as SELECT_DOMAIN
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNKNOWN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from . import get_appliance_id, merge_dict_recursive, setup_integration


@pytest.fixture(autouse=True)
def override_platforms() -> Generator[None]:
    """Override PLATFORMS."""
    with patch("custom_components.electrolux_pro.PLATFORMS", [Platform.SELECT]):
        yield


@pytest.mark.usefixtures("appliances")
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_select(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test states of the select."""
    await setup_integration(hass, mock_config_entry)
    await snapshot_platform(hass, entity_registry, snapshot, mock_config_entry.entry_id)


@pytest.mark.parametrize(
    (
        "appliance_fixture",
        "entity_id",
        "appliance_state",
    ),
    [
        (
            "tumble_dryer",
            "select.dryer_program",
            {},
        ),
    ],
)
@pytest.mark.parametrize(
    ("option", "commands"),
    [
        (
            "bed_linen_xl",
            [{"userSelections": {"programUID": "BED_LINEN_PLUS_PR_BEDDINGPLUS"}}],
        ),
        (
            "cotton",
            [{"userSelections": {"programUID": "COTTON_PR_COTTONS"}}],
        ),
        (
            "cotton_eco",
            [{"userSelections": {"programUID": "COTTON_PR_ENERGYSAVER"}}],
        ),
        (
            "refresh",
            [{"userSelections": {"programUID": "DRY_CLEANING_PR_REFRESH"}}],
        ),
        ("duvet", [{"userSelections": {"programUID": "DUVET_PR_DUVET"}}]),
        (
            "delicates",
            [{"userSelections": {"programUID": "EXTRA_DELICATE_PR_DELICATES"}}],
        ),
        ("denim", [{"userSelections": {"programUID": "JEANS_PR_DENIM"}}]),
        (
            "outdoor",
            [{"userSelections": {"programUID": "OUTD_PROOF_PR_OUTDOOR"}}],
        ),
        ("silk", [{"userSelections": {"programUID": "SILK_DRY_PR_SILK"}}]),
        ("sports", [{"userSelections": {"programUID": "SPORTS_PR_SPORT"}}]),
        (
            "synthetics",
            [{"userSelections": {"programUID": "SYNTHETIC_PR_SYNTHETICS"}}],
        ),
        (
            "drying_rack",
            [{"userSelections": {"programUID": "TIMEDRY_PR_DRYINGRACK"}}],
        ),
        (
            "mixed",
            [{"userSelections": {"programUID": "UNIVERSAL_PR_MIXEDPLUSNOTXL"}}],
        ),
        (
            "wool",
            [{"userSelections": {"programUID": "WOOL_GOLD_PR_WOOL"}}],
        ),
    ],
)
async def test_select_dryer_program(
    hass: HomeAssistant,
    appliances: AsyncMock,
    appliance_fixture: str,
    mock_config_entry: MockConfigEntry,
    entity_id: str,
    appliance_state: dict[str, Any],
    option: str,
    commands: list[dict[str, Any]],
) -> None:
    """Test dryer program commands."""

    await command_test(
        hass,
        appliances,
        appliance_fixture,
        mock_config_entry,
        entity_id,
        appliance_state,
        {"option": option},
        commands,
    )


@pytest.mark.parametrize(
    (
        "appliance_fixture",
        "entity_id",
        "appliance_state",
    ),
    [
        (
            "fenix_oven",
            "select.fenix_program",
            {},
        ),
    ],
)
@pytest.mark.parametrize(
    ("option", "commands"),
    [
        (
            "air_sous_vide",
            [{"program": "AIR_SOUS_VIDE"}],
        ),
        (
            "bottom",
            [{"program": "BOTTOM"}],
        ),
        (
            "grill",
            [{"program": "GRILL"}],
        ),
        (
            "turbo_grill",
            [{"program": "GRILL_FAN"}],
        ),
        (
            "pizza",
            [{"program": "PIZZA"}],
        ),
    ],
)
async def test_select_oven_program(
    hass: HomeAssistant,
    appliances: AsyncMock,
    appliance_fixture: str,
    mock_config_entry: MockConfigEntry,
    entity_id: str,
    appliance_state: dict[str, Any],
    option: str,
    commands: list[dict[str, Any]],
) -> None:
    """Test oven program commands."""

    await command_test(
        hass,
        appliances,
        appliance_fixture,
        mock_config_entry,
        entity_id,
        appliance_state,
        {"option": option},
        commands,
    )


@pytest.mark.parametrize(
    (
        "appliance_fixture",
        "entity_id",
        "appliance_state",
    ),
    [
        (
            "supex_structured_oven",
            "select.supex_oven_upper_cavity_program",
            {},
        ),
    ],
)
@pytest.mark.parametrize(
    ("option", "commands"),
    [
        (
            "bake",
            [{"upperOven": {"program": "BAKE"}}],
        ),
        (
            "broil",
            [{"upperOven": {"program": "BROIL"}}],
        ),
        (
            "true_fan",
            [{"upperOven": {"program": "TRUE_FAN"}}],
        ),
    ],
)
async def test_select_structured_oven_program(
    hass: HomeAssistant,
    appliances: AsyncMock,
    appliance_fixture: str,
    mock_config_entry: MockConfigEntry,
    entity_id: str,
    appliance_state: dict[str, Any],
    option: str,
    commands: list[dict[str, Any]],
) -> None:
    """Test structured oven program commands."""

    await command_test(
        hass,
        appliances,
        appliance_fixture,
        mock_config_entry,
        entity_id,
        appliance_state,
        {"option": option},
        commands,
    )


@pytest.mark.parametrize(
    (
        "appliance_fixture",
        "appliance_state",
    ),
    [
        (
            "peacock_hob",
            {},
        ),
    ],
)
@pytest.mark.parametrize(
    ("entity_id", "option", "commands"),
    [
        # fan speed tests
        (
            "select.peacock_hob_fan_level",
            "low",
            [{"hobHood": {"hobToHoodFanSpeed": "STEP_1"}}],
        ),
        (
            "select.peacock_hob_fan_level",
            "medium",
            [{"hobHood": {"hobToHoodFanSpeed": "STEP_2"}}],
        ),
        (
            "select.peacock_hob_fan_level",
            "high",
            [{"hobHood": {"hobToHoodFanSpeed": "STEP_3"}}],
        ),
        # hood state tests
        (
            "select.peacock_hob_hood_state",
            "auto",
            [{"hobHood": {"hobToHoodState": "AUTOMATIC"}}],
        ),
        (
            "select.peacock_hob_hood_state",
            "manual",
            [{"hobHood": {"hobToHoodState": "MANUAL"}}],
        ),
    ],
)
async def test_select_hob(
    hass: HomeAssistant,
    appliances: AsyncMock,
    appliance_fixture: str,
    mock_config_entry: MockConfigEntry,
    entity_id: str,
    appliance_state: dict[str, Any],
    option: str,
    commands: list[dict[str, Any]],
) -> None:
    """Test hob commands."""

    await command_test(
        hass,
        appliances,
        appliance_fixture,
        mock_config_entry,
        entity_id,
        appliance_state,
        {"option": option},
        commands,
    )


@pytest.mark.parametrize(
    (
        "appliance_fixture",
        "appliance_state",
    ),
    [
        (
            "hood",
            {},
        ),
    ],
)
@pytest.mark.parametrize(
    ("entity_id", "option", "commands"),
    [
        # fan level tests
        (
            "select.ceiling_hood_fan_level",
            "low",
            [{"hoodFanLevel": "STEP_1"}],
        ),
        (
            "select.ceiling_hood_fan_level",
            "medium",
            [{"hoodFanLevel": "STEP_2"}],
        ),
        (
            "select.ceiling_hood_fan_level",
            "high",
            [{"hoodFanLevel": "STEP_3"}],
        ),
    ],
)
async def test_select_hood(
    hass: HomeAssistant,
    appliances: AsyncMock,
    appliance_fixture: str,
    mock_config_entry: MockConfigEntry,
    entity_id: str,
    appliance_state: dict[str, Any],
    option: str,
    commands: list[dict[str, Any]],
) -> None:
    """Test hob commands."""

    await command_test(
        hass,
        appliances,
        appliance_fixture,
        mock_config_entry,
        entity_id,
        appliance_state,
        {"option": option},
        commands,
    )


async def command_test(
    hass: HomeAssistant,
    appliances: AsyncMock,
    appliance_fixture: str,
    mock_config_entry: MockConfigEntry,
    entity_id: str,
    appliance_state: dict[str, Any],
    data: dict[str, Any],
    commands: list[dict[str, Any]],
) -> None:
    """Test command."""

    appliance_id = get_appliance_id(appliance_fixture)

    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"] = merge_dict_recursive(
        state.properties["reported"], appliance_state
    )

    appliances.get_appliance_state.side_effect = None
    appliances.get_appliance_state.return_value = state

    await setup_integration(hass, mock_config_entry)

    await hass.services.async_call(
        SELECT_DOMAIN,
        "select_option",
        {ATTR_ENTITY_ID: entity_id} | data,
        blocking=True,
    )
    assert appliances.send_command.mock_calls == [
        call(appliance_id, command) for command in commands
    ]


UNMAPPED_OPTION_LOG = "Unmapped Electrolux option found for program: %s"


@pytest.mark.parametrize("appliance_fixture", ["supex_structured_oven"])
@pytest.mark.parametrize(
    "unmapped_program",
    [
        pytest.param("UNMAPPED_FUTURE_PROGRAM", id="future_program"),
        pytest.param("ASSIST_BAGUETTE", id="unsupported_program"),
    ],
)
async def test_unmapped_program_logged_once(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
    unmapped_program: str,
) -> None:
    """Test an unmapped program is logged once, not on every state update."""
    await setup_integration(hass, mock_config_entry)

    handle_event = appliances.add_listener.call_args.args[1]
    for _ in range(3):
        handle_event(
            {
                "applianceId": get_appliance_id("supex_structured_oven"),
                "property": "upperOven/program",
                "value": unmapped_program,
            }
        )
        await hass.async_block_till_done()

    assert caplog.text.count(UNMAPPED_OPTION_LOG % unmapped_program) == 1
    state = hass.states.get("select.supex_oven_upper_cavity_program")
    assert state is not None
    assert state.state == STATE_UNKNOWN


@pytest.mark.parametrize("appliance_fixture", ["supex_structured_oven"])
async def test_guided_oven_program_mapped(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test GUIDED_* oven programs are mapped and selectable."""
    await setup_integration(hass, mock_config_entry)

    state = hass.states.get("select.supex_oven_upper_cavity_program")
    assert state is not None
    assert "guided_steam" in state.attributes["options"]
    assert "guided_airfry" in state.attributes["options"]

    await hass.services.async_call(
        SELECT_DOMAIN,
        "select_option",
        {
            ATTR_ENTITY_ID: "select.supex_oven_upper_cavity_program",
            "option": "guided_steam",
        },
        blocking=True,
    )
    assert appliances.send_command.mock_calls == [
        call(
            get_appliance_id("supex_structured_oven"),
            {"upperOven": {"program": "GUIDED_STEAM"}},
        )
    ]


@pytest.mark.parametrize("appliance_fixture", ["tumble_dryer"])
async def test_select_command_uses_coordinator_error_handling(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test select.py routes commands through coordinator.send_command()."""
    appliance_id = get_appliance_id("tumble_dryer")
    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    appliances.get_appliance_state.side_effect = None
    appliances.get_appliance_state.return_value = state

    await setup_integration(hass, mock_config_entry)
    appliances.send_command.side_effect = ApplianceClientException(
        status=406, message="Validation error"
    )

    with pytest.raises(HomeAssistantError) as exc_info:
        await hass.services.async_call(
            SELECT_DOMAIN,
            "select_option",
            {
                ATTR_ENTITY_ID: "select.dryer_program",
                "option": "cotton",
            },
            blocking=True,
        )
    assert exc_info.value.translation_key == "command_validation_failed"


@pytest.mark.parametrize("appliance_fixture", ["supex_structured_oven"])
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_so_extended_selects_and_water_hardness_sort(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test extended SO selects including sorted water_hardness and typo-fixed language."""
    appliance_id = get_appliance_id("supex_structured_oven")
    app_data = (await appliances.get_appliance_data())[0]
    app_data.details.capabilities.update(
        {
            "displayLight": {
                "access": "readwrite",
                "values": {"DISPLAY_LIGHT_1": {}, "DISPLAY_LIGHT_5": {}},
            },
            "keySoundTone": {
                "access": "readwrite",
                "values": {"NONE": {}, "CLICK": {}},
            },
            "clockStyle": {
                "access": "readwrite",
                "values": {"DIGITAL": {}, "ANALOG": {}},
            },
            "language": {
                "access": "readwrite",
                "values": {
                    "ENGLISH": {},
                    "BRAZILIAN_PORTUGUES": {},
                    "UKRANIAN": {},
                },
            },
            "localTimeAutomaticMode": {
                "access": "readwrite",
                "values": {"ON": {}, "OFF": {}},
            },
            "temperatureRepresentation": {
                "access": "readwrite",
                "values": {"CELSIUS": {}, "FAHRENHEIT": {}},
            },
            "waterHardness": {
                "access": "readwrite",
                "values": {"STEP_10": {}, "STEP_2": {}, "STEP_1": {}, "HARD": {}},
            },
        }
    )
    app_data.details.capabilities["upperOven"]["fastHeatUpFeature"] = {
        "access": "readwrite",
        "values": {"ON": {}, "OFF": {}},
    }
    app_data.details.capabilities["upperOven"]["targetDurationEndAction"] = {
        "access": "readwrite",
        "values": {"END_ACTION_STOP": {}, "END_ACTION_KEEP_WARM": {}},
    }
    app_data.details.capabilities["upperOven"][
        "targetFoodProbeTemperatureEndAction"
    ] = {
        "access": "readwrite",
        "values": {"END_ACTION_STOP": {}, "END_ACTION_ALARM": {}},
    }

    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"].update(
        {
            "remoteControl": "ENABLED",
            "displayLight": "DISPLAY_LIGHT_5",
            "keySoundTone": "NONE",
            "clockStyle": "DIGITAL",
            "language": "UKRANIAN",
            "localTimeAutomaticMode": "ON",
            "temperatureRepresentation": "CELSIUS",
            "waterHardness": "STEP_2",
        }
    )
    state.properties["reported"]["upperOven"].update(
        {
            "fastHeatUpFeature": "ON",
            "targetDurationEndAction": "END_ACTION_STOP",
            "targetFoodProbeTemperatureEndAction": "END_ACTION_ALARM",
        }
    )

    await setup_integration(hass, mock_config_entry)

    assert hass.states.get("select.supex_oven_display_light").state == "5"
    assert hass.states.get("select.supex_oven_key_sound_tone").state == "none"
    assert hass.states.get("select.supex_oven_language").state == "ukrainian"
    assert "brazilian_portuguese" in hass.states.get("select.supex_oven_language").attributes["options"]
    wh = hass.states.get("select.supex_oven_water_hardness")
    assert wh.attributes["options"] == ["step_1", "step_2", "step_10", "hard"]
    assert hass.states.get("select.supex_oven_upper_cavity_fast_heat_up").state == "on"
    assert hass.states.get("select.supex_oven_upper_cavity_duration_end_action").state == "stop"

    await hass.services.async_call(
        SELECT_DOMAIN,
        "select_option",
        {ATTR_ENTITY_ID: "select.supex_oven_display_light", "option": "1"},
        blocking=True,
    )
    appliances.send_command.assert_called_once_with(
        appliance_id, {"displayLight": "DISPLAY_LIGHT_1"}
    )


@pytest.mark.parametrize("appliance_fixture", ["tumble_dryer"])
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_td_extended_selects(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test TD dryness_level, humidity_target, steam_level, end_of_cycle_sound, water_hardness."""
    appliance_id = get_appliance_id("tumble_dryer")
    app_data = (await appliances.get_appliance_data())[0]
    app_data.details.capabilities["userSelections/drynessValue"] = {
        "access": "readwrite",
        "values": {"EXTRA_DRY": {}, "CUPBOARD_DRY": {}},
    }
    app_data.details.capabilities["userSelections/humidityTarget"] = {
        "access": "readwrite",
        "values": {"IRON": {}, "CUPBOARD": {}},
    }
    app_data.details.capabilities["userSelections/steamValue"] = {
        "access": "readwrite",
        "values": {"STEAM_OFF": {}, "STEAM_HIGH": {}},
    }
    app_data.details.capabilities["endOfCycleSound"] = {
        "access": "readwrite",
        "values": {"ON": {}, "OFF": {}},
    }

    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"]["remoteControl"] = "ENABLED"
    state.properties["reported"]["endOfCycleSound"] = "ON"
    state.properties["reported"]["userSelections"].update(
        {
            "drynessValue": "EXTRA_DRY",
            "humidityTarget": "CUPBOARD",
            "steamValue": "STEAM_HIGH",
        }
    )

    await setup_integration(hass, mock_config_entry)

    assert hass.states.get("select.dryer_dryness_level").state == "extra_dry"
    assert hass.states.get("select.dryer_humidity_target").state == "cupboard"
    assert hass.states.get("select.dryer_steam_level").state == "high"
    assert hass.states.get("select.dryer_end_of_cycle_sound").state == "on"

    await hass.services.async_call(
        SELECT_DOMAIN,
        "select_option",
        {ATTR_ENTITY_ID: "select.dryer_steam_level", "option": "off"},
        blocking=True,
    )
    appliances.send_command.assert_called_once_with(
        appliance_id, {"userSelections": {"steamValue": "STEAM_OFF"}}
    )


@pytest.mark.parametrize("appliance_fixture", ["dish_washer"])
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_dw_extended_selects(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test DW display_light, display_on_floor, end_of_cycle_sound, water_hardness."""
    appliance_id = get_appliance_id("dish_washer")
    app_data = (await appliances.get_appliance_data())[0]
    app_data.details.capabilities.update(
        {
            "displayLight": {
                "access": "readwrite",
                "values": {"DISPLAY_LIGHT_1": {}, "DISPLAY_LIGHT_3": {}},
            },
            "displayOnFloor": {
                "access": "readwrite",
                "values": {"ON": {}, "OFF": {}},
            },
            "endOfCycleSound": {
                "access": "readwrite",
                "values": {"ON": {}, "OFF": {}},
            },
        }
    )
    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"].update(
        {
            "remoteControl": "ENABLED",
            "displayLight": "DISPLAY_LIGHT_3",
            "displayOnFloor": "ON",
            "endOfCycleSound": "OFF",
        }
    )

    await setup_integration(hass, mock_config_entry)

    assert hass.states.get("select.dish_washer_display_light").state == "3"
    assert hass.states.get("select.dish_washer_display_on_floor").state == "on"
    assert hass.states.get("select.dish_washer_end_of_cycle_sound").state == "off"

    await hass.services.async_call(
        SELECT_DOMAIN,
        "select_option",
        {ATTR_ENTITY_ID: "select.dish_washer_display_on_floor", "option": "off"},
        blocking=True,
    )
    appliances.send_command.assert_called_once_with(
        appliance_id, {"displayOnFloor": "OFF"}
    )


@pytest.mark.parametrize("appliance_fixture", ["supex_structured_oven"])
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_so_temperature_unit_descriptive_and_kelvin(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Test SO temperature_unit maps DESCRIPTIVE and KELVIN without warnings."""
    appliance_id = get_appliance_id("supex_structured_oven")
    app_data = (await appliances.get_appliance_data())[0]
    app_data.details.capabilities.update(
        {
            "temperatureRepresentation": {
                "access": "readwrite",
                "type": "string",
                "values": {
                    "CELSIUS": {},
                    "FAHRENHEIT": {},
                    "KELVIN": {},
                    "DESCRIPTIVE": {},
                },
            }
        }
    )
    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"].update(
        {"remoteControl": "ENABLED", "temperatureRepresentation": "DESCRIPTIVE"}
    )

    with caplog.at_level("WARNING"):
        await setup_integration(hass, mock_config_entry)

    entity_state = hass.states.get("select.supex_oven_temperature_unit")
    assert entity_state is not None
    assert entity_state.state == "descriptive"
    assert entity_state.attributes["options"] == [
        "celsius",
        "descriptive",
        "fahrenheit",
        "kelvin",
    ]
    assert "Unmapped Electrolux option found for temperature_unit" not in caplog.text
