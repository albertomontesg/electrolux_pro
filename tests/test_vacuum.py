"""Vacuum tests of Electrolux integration."""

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
from pytest_homeassistant_custom_component.typing import WebSocketGenerator
from syrupy.assertion import SnapshotAssertion

from homeassistant.components.vacuum import DOMAIN as VACUUM_DOMAIN, Segment
from homeassistant.const import ATTR_ENTITY_ID, Platform
from homeassistant.core import HomeAssistant, ServiceValidationError
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from . import get_appliance_id, merge_dict_recursive, setup_integration


@pytest.fixture(autouse=True)
def override_platforms() -> Generator[None]:
    """Override PLATFORMS."""
    with patch("custom_components.electrolux_pro.PLATFORMS", [Platform.VACUUM]):
        yield


@pytest.mark.usefixtures("appliances")
async def test_vacuum(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test states of the vacuum."""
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
        # 700series RVC command tests
        (
            "700series_vacuum",
            "vacuum.700series_vacuum",
            {},
            "start",
            {},
            [{"cleaningCommand": "startGlobalClean"}],
        ),
        (
            "700series_vacuum",
            "vacuum.700series_vacuum",
            {"state": "paused"},
            "start",
            {},
            [{"cleaningCommand": "resumeClean"}],
        ),
        (
            "700series_vacuum",
            "vacuum.700series_vacuum",
            {},
            "stop",
            {},
            [{"cleaningCommand": "stopClean"}],
        ),
        (
            "700series_vacuum",
            "vacuum.700series_vacuum",
            {},
            "pause",
            {},
            [{"cleaningCommand": "pauseClean"}],
        ),
        (
            "700series_vacuum",
            "vacuum.700series_vacuum",
            {},
            "return_to_base",
            {},
            [{"cleaningCommand": "startGoToCharger"}],
        ),
        (
            "700series_vacuum",
            "vacuum.700series_vacuum",
            {},
            "set_fan_speed",
            {"fan_speed": "energy_saving"},
            [{"vacuumMode": "energySaving"}],
        ),
        (
            "700series_vacuum",
            "vacuum.700series_vacuum",
            {},
            "set_fan_speed",
            {"fan_speed": "quiet"},
            [{"vacuumMode": "quiet"}],
        ),
        (
            "700series_vacuum",
            "vacuum.700series_vacuum",
            {},
            "set_fan_speed",
            {"fan_speed": "standard"},
            [{"vacuumMode": "standard"}],
        ),
        (
            "700series_vacuum",
            "vacuum.700series_vacuum",
            {},
            "set_fan_speed",
            {"fan_speed": "powerful"},
            [{"vacuumMode": "powerful"}],
        ),
        (
            "700series_vacuum",
            "vacuum.700series_vacuum",
            {},
            "set_fan_speed",
            {"fan_speed": "max_power"},
            [{"vacuumMode": "maxPower"}],
        ),
        # cybele RVC command tests
        (
            "cybele_vacuum",
            "vacuum.cybele_vacuum",
            {},
            "start",
            {},
            [{"cleaningCommand": "startGlobalClean"}],
        ),
        (
            "cybele_vacuum",
            "vacuum.cybele_vacuum",
            {"state": "paused"},
            "start",
            {},
            [{"cleaningCommand": "resumeClean"}],
        ),
        (
            "cybele_vacuum",
            "vacuum.cybele_vacuum",
            {},
            "stop",
            {},
            [{"cleaningCommand": "stopClean"}],
        ),
        (
            "cybele_vacuum",
            "vacuum.cybele_vacuum",
            {},
            "pause",
            {},
            [{"cleaningCommand": "pauseClean"}],
        ),
        (
            "cybele_vacuum",
            "vacuum.cybele_vacuum",
            {},
            "return_to_base",
            {},
            [{"cleaningCommand": "startGoToCharger"}],
        ),
        (
            "cybele_vacuum",
            "vacuum.cybele_vacuum",
            {},
            "set_fan_speed",
            {"fan_speed": "energy_saving"},
            [{"vacuumMode": "energySaving"}],
        ),
        (
            "cybele_vacuum",
            "vacuum.cybele_vacuum",
            {},
            "set_fan_speed",
            {"fan_speed": "quiet"},
            [{"vacuumMode": "quiet"}],
        ),
        (
            "cybele_vacuum",
            "vacuum.cybele_vacuum",
            {},
            "set_fan_speed",
            {"fan_speed": "standard"},
            [{"vacuumMode": "standard"}],
        ),
        (
            "cybele_vacuum",
            "vacuum.cybele_vacuum",
            {},
            "set_fan_speed",
            {"fan_speed": "powerful"},
            [{"vacuumMode": "powerful"}],
        ),
        (
            "cybele_vacuum",
            "vacuum.cybele_vacuum",
            {},
            "set_fan_speed",
            {"fan_speed": "max"},
            [{"vacuumMode": "max"}],
        ),
        # gordias RVC command tests
        (
            "gordias_vacuum",
            "vacuum.gordias_vacuum",
            {},
            "start",
            {},
            [{"cleaningCommand": "startGlobalClean"}],
        ),
        (
            "gordias_vacuum",
            "vacuum.gordias_vacuum",
            {"state": "paused"},
            "start",
            {},
            [{"cleaningCommand": "resumeClean"}],
        ),
        (
            "gordias_vacuum",
            "vacuum.gordias_vacuum",
            {},
            "stop",
            {},
            [{"cleaningCommand": "stopClean"}],
        ),
        (
            "gordias_vacuum",
            "vacuum.gordias_vacuum",
            {},
            "pause",
            {},
            [{"cleaningCommand": "pauseClean"}],
        ),
        (
            "gordias_vacuum",
            "vacuum.gordias_vacuum",
            {},
            "return_to_base",
            {},
            [{"cleaningCommand": "startGoToCharger"}],
        ),
        (
            "gordias_vacuum",
            "vacuum.gordias_vacuum",
            {},
            "set_fan_speed",
            {"fan_speed": "energy_saving"},
            [{"vacuumMode": "energySaving"}],
        ),
        (
            "gordias_vacuum",
            "vacuum.gordias_vacuum",
            {},
            "set_fan_speed",
            {"fan_speed": "quiet"},
            [{"vacuumMode": "quiet"}],
        ),
        (
            "gordias_vacuum",
            "vacuum.gordias_vacuum",
            {},
            "set_fan_speed",
            {"fan_speed": "standard"},
            [{"vacuumMode": "standard"}],
        ),
        (
            "gordias_vacuum",
            "vacuum.gordias_vacuum",
            {},
            "set_fan_speed",
            {"fan_speed": "powerful"},
            [{"vacuumMode": "powerful"}],
        ),
        # pure i9 RVC command tests
        (
            "purei9_vacuum",
            "vacuum.pure_i9_vacuum",
            {},
            "start",
            {},
            [{"CleaningCommand": "play"}],
        ),
        (
            "purei9_vacuum",
            "vacuum.pure_i9_vacuum",
            {"robotStatus": 2},
            "start",
            {},
            [{"CleaningCommand": "play"}],
        ),
        (
            "purei9_vacuum",
            "vacuum.pure_i9_vacuum",
            {},
            "stop",
            {},
            [{"CleaningCommand": "stop"}],
        ),
        (
            "purei9_vacuum",
            "vacuum.pure_i9_vacuum",
            {},
            "pause",
            {},
            [{"CleaningCommand": "pause"}],
        ),
        (
            "purei9_vacuum",
            "vacuum.pure_i9_vacuum",
            {},
            "return_to_base",
            {},
            [{"CleaningCommand": "home"}],
        ),
        (
            "purei9_vacuum",
            "vacuum.pure_i9_vacuum",
            {},
            "set_fan_speed",
            {"fan_speed": "silent"},
            [{"powerMode": 1}],
        ),
        (
            "purei9_vacuum",
            "vacuum.pure_i9_vacuum",
            {},
            "set_fan_speed",
            {"fan_speed": "smart"},
            [{"powerMode": 2}],
        ),
        (
            "purei9_vacuum",
            "vacuum.pure_i9_vacuum",
            {},
            "set_fan_speed",
            {"fan_speed": "power"},
            [{"powerMode": 3}],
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
    """Test vacuum commands."""

    appliance_id = get_appliance_id(appliance_fixture)

    state = await appliances.get_appliance_state(appliance_id)
    state.properties["reported"] = merge_dict_recursive(
        state.properties["reported"], appliance_state
    )

    appliances.get_appliance_state.side_effect = None
    appliances.get_appliance_state.return_value = state

    await setup_integration(hass, mock_config_entry)

    await hass.services.async_call(
        VACUUM_DOMAIN,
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
    ),
    [
        (
            "cybele_vacuum",
            "vacuum.cybele_vacuum",
        ),
    ],
)
@pytest.mark.parametrize(
    (
        "appliance_state",
        "service",
        "data",
        "error",
        "ha_error_reason",
    ),
    [
        # non-model specific error tests
        (
            {},
            "start",
            {},
            ApplianceClientException(),
            "generic_error",
        ),
        (
            {"state": "paused"},
            "start",
            {},
            ApplianceClientException(),
            "generic_error",
        ),
        (
            {},
            "stop",
            {},
            ApplianceClientException(),
            "generic_error",
        ),
        (
            {},
            "pause",
            {},
            ApplianceClientException(),
            "generic_error",
        ),
        (
            {},
            "return_to_base",
            {},
            ApplianceClientException(),
            "generic_error",
        ),
        (
            {},
            "set_fan_speed",
            {"fan_speed": "energy_saving"},
            ApplianceClientException(),
            "generic_error",
        ),
    ],
)
async def test_command_backend_errors(
    hass: HomeAssistant,
    appliances: AsyncMock,
    appliance_fixture: str,
    mock_config_entry: MockConfigEntry,
    entity_id: str,
    appliance_state: dict[str, Any],
    service: str,
    data: dict[str, Any],
    error: Exception,
    ha_error_reason: str,
) -> None:
    """Test vacuum command backend errors (being raised from the SDK)."""

    appliance_id = get_appliance_id(appliance_fixture)

    state = await appliances.get_appliance_state(appliance_id)
    state.properties["reported"] = merge_dict_recursive(
        state.properties["reported"], appliance_state
    )

    appliances.get_appliance_state.side_effect = None
    appliances.get_appliance_state.return_value = state

    appliances.send_command.side_effect = error

    await setup_integration(hass, mock_config_entry)

    with pytest.raises(HomeAssistantError) as exc_info:
        await hass.services.async_call(
            VACUUM_DOMAIN,
            service,
            {ATTR_ENTITY_ID: entity_id} | data,
            blocking=True,
        )
    assert exc_info.value.translation_key == ha_error_reason


@pytest.mark.parametrize(
    (
        "appliance_fixture",
        "entity_id",
        "expected_segments",
    ),
    [
        # cybele RVC
        (
            "cybele_vacuum",
            "vacuum.cybele_vacuum",
            [
                {"id": "1_11", "name": "Map 1: Storage", "group": None},
                {"id": "1_12", "name": "Map 1: Kitchen", "group": None},
                {"id": "2_11", "name": "Map 2: Garage", "group": None},
            ],
        ),
        # gordias RVC
        (
            "gordias_vacuum",
            "vacuum.gordias_vacuum",
            [
                {"id": "1_11", "name": "Map 1: Storage", "group": None},
                {"id": "1_12", "name": "Map 1: Kitchen", "group": None},
                {"id": "2_11", "name": "Map 2: Garage", "group": None},
            ],
        ),
        # pure i9 RVC
        (
            "purei9_vacuum",
            "vacuum.pure_i9_vacuum",
            [
                {"id": "1_11", "name": "Map 1: Storage", "group": None},
                {"id": "1_12", "name": "Map 1: Kitchen", "group": None},
                {"id": "2_11", "name": "Map 2: Garage", "group": None},
            ],
        ),
    ],
)
async def test_get_segments(
    hass: HomeAssistant,
    hass_ws_client: WebSocketGenerator,
    appliances: AsyncMock,
    appliance_fixture: str,
    mock_config_entry: MockConfigEntry,
    entity_id: str,
    expected_segments: list[dict[str, str]],
) -> None:
    """Test vacuum get_segments service."""
    await setup_integration(hass, mock_config_entry)

    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {"type": "vacuum/get_segments", "entity_id": entity_id}
    )
    msg = await client.receive_json()
    assert msg["success"]
    assert msg["result"] == {"segments": expected_segments}


@pytest.mark.parametrize(
    (
        "appliance_fixture",
        "entity_id",
        "commands",
    ),
    [
        # cybele RVC
        (
            "cybele_vacuum",
            "vacuum.cybele_vacuum",
            [
                {
                    "mapCommand": "selectRoomsClean",
                    "mapId": 1,
                    "type": 0,
                    "roomInfo": [{"roomId": 11}, {"roomId": 12}],
                }
            ],
        ),
        # gordias RVC
        (
            "gordias_vacuum",
            "vacuum.gordias_vacuum",
            [
                {
                    "mapCommand": "selectRoomsClean",
                    "mapId": 1,
                    "type": 1,
                    "roomInfo": [
                        {
                            "roomId": 11,
                            "sweepMode": 0,
                            "vacuumMode": "standard",
                            "waterPumpRate": "off",
                            "numberOfCleaningRepetitions": 1,
                        },
                        {
                            "roomId": 12,
                            "sweepMode": 0,
                            "vacuumMode": "standard",
                            "waterPumpRate": "off",
                            "numberOfCleaningRepetitions": 1,
                        },
                    ],
                }
            ],
        ),
        # pure i9 RVC
        (
            "purei9_vacuum",
            "vacuum.pure_i9_vacuum",
            [
                {
                    "CustomPlay": {
                        "persistentMapId": "1",
                        "zones": [
                            {"zoneId": "11", "powerMode": 2},
                            {"zoneId": "12", "powerMode": 2},
                        ],
                    }
                }
            ],
        ),
    ],
)
async def test_clean_area(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    appliances: AsyncMock,
    appliance_fixture: str,
    mock_config_entry: MockConfigEntry,
    entity_id: str,
    commands: list[dict[str, Any]],
) -> None:
    """Test vacuum commands."""

    appliance_id = get_appliance_id(appliance_fixture)

    await setup_integration(hass, mock_config_entry)

    entity_registry.async_update_entity_options(
        entity_id,
        VACUUM_DOMAIN,
        {
            "area_mapping": {"area_id_1": ["1_11", "1_12", "2_11"]},
            "last_seen_segments": [
                {"id": "1_11", "name": "Map 1: Storage", "group": None},
                {"id": "1_12", "name": "Map 1: Kitchen", "group": None},
                {"id": "2_11", "name": "Map 2: Garage", "group": None},
            ],
        },
    )

    await hass.services.async_call(
        VACUUM_DOMAIN,
        "clean_area",
        {ATTR_ENTITY_ID: entity_id, "cleaning_area_id": ["area_id_1"]},
        blocking=True,
    )
    assert appliances.send_command.mock_calls == [
        call(appliance_id, command) for command in commands
    ]


@pytest.mark.parametrize(
    (
        "appliance_fixture",
        "entity_id",
        "error_reason",
    ),
    [
        # cybele RVC
        (
            "cybele_vacuum",
            "vacuum.cybele_vacuum",
            "no_map_selected",
        ),
        # gordias RVC
        (
            "gordias_vacuum",
            "vacuum.gordias_vacuum",
            "no_map_selected",
        ),
    ],
)
async def test_clean_area_errors(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    appliances: AsyncMock,
    appliance_fixture: str,
    mock_config_entry: MockConfigEntry,
    entity_id: str,
    error_reason: str,
) -> None:
    """Test vacuum commands."""

    await setup_integration(hass, mock_config_entry)

    appliances.get_memory_maps.side_effect = None
    appliances.get_memory_maps.return_value = []

    entity_registry.async_update_entity_options(
        entity_id,
        VACUUM_DOMAIN,
        {
            "area_mapping": {"area_id_1": ["1_11", "1_12", "2_11"]},
            "last_seen_segments": [
                {"id": "1_11", "name": "Map 1: Storage", "group": None},
                {"id": "1_12", "name": "Map 1: Kitchen", "group": None},
                {"id": "2_11", "name": "Map 2: Garage", "group": None},
            ],
        },
    )

    with pytest.raises(ServiceValidationError) as exc_info:
        await hass.services.async_call(
            VACUUM_DOMAIN,
            "clean_area",
            {ATTR_ENTITY_ID: entity_id, "cleaning_area_id": ["area_id_1"]},
            blocking=True,
        )
    assert exc_info.value.translation_key == error_reason
    appliances.send_command.assert_not_called()


@pytest.mark.parametrize("appliance_fixture", ["cybele_vacuum"])
async def test_vacuum_segment_change_detection_and_error_handling(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test vacuum segment change detection creates repair issue and handles SDK errors."""
    appliance_id = get_appliance_id("cybele_vacuum")
    await setup_integration(hass, mock_config_entry)
    coordinator = mock_config_entry.runtime_data.coordinators[appliance_id]
    entity_id = "vacuum.cybele_vacuum"

    entity_registry.async_update_entity_options(
        entity_id,
        VACUUM_DOMAIN,
        {
            "area_mapping": {"area_id_1": ["1_11"]},
            "last_seen_segments": [
                {"id": "1_99", "name": "Old Room", "group": None},
            ],
        },
    )

    with patch(
        "custom_components.electrolux_pro.vacuum.ElectroluxVacuumEntity.async_create_segments_issue"
    ) as mock_issue:
        coordinator.async_set_updated_data(coordinator.data)
        await hass.async_block_till_done()
        mock_issue.assert_called_once()

    # Same segments should NOT raise a new issue
    entity_comp = hass.data["entity_components"][VACUUM_DOMAIN]
    vac_entity = entity_comp.get_entity(entity_id)
    assert vac_entity is not None
    assert vac_entity._is_same_segments(
        [Segment(id="1_11", name="Room")], [Segment(id="1_11", name="Room")]
    )
    assert not vac_entity._is_same_segments(
        [Segment(id="1_11", name="Room")], [Segment(id="1_11", name="Renamed")]
    )

    # SDK error during segment check should be caught and logged without crashing
    appliances.get_memory_maps.side_effect = ApplianceClientException(
        status=500, message="map fetch error"
    )
    await vac_entity._check_for_segments_update()

    # Empty zone_ids early return
    appliances.send_command.reset_mock()
    await vac_entity.async_clean_segments([])
    appliances.send_command.assert_not_called()
