"""Sensor tests of Electrolux integration."""

from collections.abc import Generator
from typing import Any
from unittest.mock import AsyncMock, patch

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, snapshot_platform
from syrupy.assertion import SnapshotAssertion

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from . import get_appliance_id, merge_dict_recursive, setup_integration

DISABLED_ENTITIES: list[str] = [
    "sensor.dishwasher_end_at",
    "sensor.dishwasher_start_at",
    "sensor.dishwasher_time_left",
    "sensor.dryer_end_at",
    "sensor.dryer_start_at",
    "sensor.dryer_time_left",
    "sensor.washer_dryer_end_at",
    "sensor.washer_dryer_start_at",
    "sensor.washer_dryer_time_left",
    "sensor.washing_machine_end_at",
    "sensor.washing_machine_start_at",
    "sensor.washing_machine_time_left",
    "sensor.fenix_start_at",
    "sensor.fenix_running_time",
    "sensor.fenix_time_left",
]


@pytest.fixture(autouse=True)
def override_platforms() -> Generator[None]:
    """Override PLATFORMS."""
    with patch("custom_components.electrolux_pro.PLATFORMS", [Platform.SENSOR]):
        yield


@pytest.mark.usefixtures("appliances")
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_sensor(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
    mock_config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Test states of the sensor."""
    freezer.move_to("2026-09-29 12:00:00+00:00")
    await setup_integration(hass, mock_config_entry)
    await snapshot_platform(hass, entity_registry, snapshot, mock_config_entry.entry_id)


@pytest.mark.parametrize(
    (
        "iso_string_now",
        "appliance_fixture",
        "entity_id",
        "appliance_state",
        "expected_state",
    ),
    [
        # oven start_at sensor tests
        (
            "2026-09-29 12:00:00+00:00",
            "fenix_oven",
            "sensor.fenix_start_at",
            {"applianceState": "DELAYED_START", "startTime": 600},
            dt_util.parse_datetime("2026-09-29 12:10:00+00:00").isoformat(),
        ),
        (
            "2026-09-29 12:00:10+00:00",
            "fenix_oven",
            "sensor.fenix_start_at",
            {"applianceState": "DELAYED_START", "startTime": 600},
            dt_util.parse_datetime("2026-09-29 12:10:00+00:00").isoformat(),
        ),
        (
            "2026-09-29 12:00:00+00:00",
            "fenix_oven",
            "sensor.fenix_start_at",
            {"applianceState": "RUNNING"},
            "unknown",
        ),
        (
            "2026-09-29 12:00:00+00:00",
            "fenix_oven",
            "sensor.fenix_start_at",
            {"applianceState": "RUNNING", "startTime": 600},
            "unknown",
        ),
        (
            "2026-09-29 12:00:00+00:00",
            "fenix_oven",
            "sensor.fenix_start_at",
            {"applianceState": "DELAYED_START", "startTime": -1},
            "unknown",
        ),
        # care appliance (dishwasher) start_at sensor tests
        (
            "2026-09-29 12:00:00+00:00",
            "dish_washer",
            "sensor.dish_washer_start_at",
            {"applianceState": "DELAYED_START", "startTime": 600},
            dt_util.parse_datetime("2026-09-29 12:10:00+00:00").isoformat(),
        ),
        (
            "2026-09-29 12:00:00+00:00",
            "dish_washer",
            "sensor.dish_washer_start_at",
            {"applianceState": "DELAYED_START", "stopTime": 1800, "timeToEnd": 600},
            dt_util.parse_datetime("2026-09-29 12:20:00+00:00").isoformat(),
        ),
        (
            "2026-09-29 12:00:10+00:00",
            "dish_washer",
            "sensor.dish_washer_start_at",
            {"applianceState": "DELAYED_START", "startTime": 600},
            dt_util.parse_datetime("2026-09-29 12:10:00+00:00").isoformat(),
        ),
        (
            "2026-09-29 12:00:00+00:00",
            "dish_washer",
            "sensor.dish_washer_start_at",
            {"applianceState": "RUNNING"},
            "unknown",
        ),
        (
            "2026-09-29 12:00:00+00:00",
            "dish_washer",
            "sensor.dish_washer_start_at",
            {"applianceState": "RUNNING", "startTime": 600},
            "unknown",
        ),
        (
            "2026-09-29 12:00:00+00:00",
            "dish_washer",
            "sensor.dish_washer_start_at",
            {"applianceState": "DELAYED_START", "startTime": -1},
            "unknown",
        ),
        # care appliance (dishwasher) end_at sensor tests
        (
            "2026-09-29 12:00:00+00:00",
            "dish_washer",
            "sensor.dish_washer_end_at",
            {"applianceState": "DELAYED_START", "stopTime": 600},
            dt_util.parse_datetime("2026-09-29 12:10:00+00:00").isoformat(),
        ),
        (
            "2026-09-29 12:00:00+00:00",
            "dish_washer",
            "sensor.dish_washer_end_at",
            {"applianceState": "DELAYED_START", "startTime": 600, "timeToEnd": 600},
            dt_util.parse_datetime("2026-09-29 12:20:00+00:00").isoformat(),
        ),
        (
            "2026-09-29 12:00:10+00:00",
            "dish_washer",
            "sensor.dish_washer_end_at",
            {"applianceState": "DELAYED_START", "stopTime": 600},
            dt_util.parse_datetime("2026-09-29 12:10:00+00:00").isoformat(),
        ),
        (
            "2026-09-29 12:00:00+00:00",
            "dish_washer",
            "sensor.dish_washer_end_at",
            {"applianceState": "RUNNING", "timeToEnd": 720},
            dt_util.parse_datetime("2026-09-29 12:12:00+00:00").isoformat(),
        ),
        (
            "2026-09-29 12:00:00+00:00",
            "dish_washer",
            "sensor.dish_washer_end_at",
            {"applianceState": "RUNNING", "startTime": 600, "timeToEnd": -1},
            "unknown",
        ),
        (
            "2026-09-29 12:00:00+00:00",
            "dish_washer",
            "sensor.dish_washer_end_at",
            {"applianceState": "PAUSED", "timeToEnd": 720},
            "unknown",
        ),
    ],
)
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_timestamp_sensors(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    appliances: AsyncMock,
    iso_string_now: str,
    appliance_fixture: str,
    entity_id: str,
    appliance_state: dict[str, Any],
    expected_state: Any,
) -> None:
    """Test states of the timestamp sensor."""
    freezer.move_to(iso_string_now)

    appliance_id = get_appliance_id(appliance_fixture)

    state = await appliances.get_appliance_state(appliance_id)
    state.properties["reported"] = merge_dict_recursive(
        state.properties["reported"], appliance_state
    )

    appliances.get_appliance_state.side_effect = None
    appliances.get_appliance_state.return_value = state

    await setup_integration(hass, mock_config_entry)

    ha_state = hass.states.get(entity_id)
    assert ha_state
    assert ha_state.state == expected_state, (
        f"Expected state for {entity_id} to be {expected_state}, but got {ha_state.state}"
    )


@pytest.mark.parametrize(
    (
        "appliance_fixture",
        "entity_id",
        "appliance_state",
        "expected_state",
        "unit",
    ),
    [
        # oven duration sensors
        (
            "fenix_oven",
            "sensor.fenix_running_time",
            {"runningTime": 1800},
            "0.5",
            "h",
        ),
        (
            "fenix_oven",
            "sensor.fenix_time_left",
            {"timeToEnd": 900},
            "0.25",
            "h",
        ),
        # care appliance (dishwasher) duration sensor(s)
        (
            "dish_washer",
            "sensor.dish_washer_time_left",
            {"applianceState": "RUNNING", "timeToEnd": 900},
            "0.25",
            "h",
        ),
        (
            "dish_washer",
            "sensor.dish_washer_time_left",
            {"applianceState": "PAUSED", "timeToEnd": 900},
            "0.25",
            "h",
        ),
    ],
)
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_duration_sensors(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_config_entry: MockConfigEntry,
    appliances: AsyncMock,
    appliance_fixture: str,
    entity_id: str,
    appliance_state: dict[str, Any],
    expected_state: Any,
    unit: str,
) -> None:
    """Test states of the duration sensors."""

    appliance_id = get_appliance_id(appliance_fixture)

    state = await appliances.get_appliance_state(appliance_id)
    state.properties["reported"] = merge_dict_recursive(
        state.properties["reported"], appliance_state
    )

    appliances.get_appliance_state.side_effect = None
    appliances.get_appliance_state.return_value = state

    await setup_integration(hass, mock_config_entry)

    ha_state = hass.states.get(entity_id)
    assert ha_state
    assert ha_state.state == expected_state, (
        f"Expected state for {entity_id} to be {expected_state}, but got {ha_state.state}"
    )
    ha_unit = ha_state.attributes.get("unit_of_measurement")
    assert ha_unit == unit, (
        f"Expected unit for {entity_id} to be {unit}, but got {ha_unit}"
    )


@pytest.mark.parametrize("appliance_fixture", ["tumble_dryer"])
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_td_extended_lts_and_diagnostic_sensors(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test TD 8 LTS sensors, eco_level sentinel 255->unknown, and DWYW/network telemetry."""
    appliance_id = get_appliance_id("tumble_dryer")
    app_data = (await appliances.get_appliance_data())[0]
    app_data.details.capabilities["fCMiscellaneousState/ecoLevel"] = {
        "access": "read",
        "type": "int",
    }
    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"].update(
        {
            "totalCycleCounter": 420,
            "totalSteamCycleCounter": 12,
            "applianceTotalWorkingTime": 36000,
            "fcOptisenseLoadWeight": 3500,
            "measuredLoadWeight": 3200,
            "dryingNominalLoadWeight": 8000,
            "minFinishInTime": 7200,
            "language": "ENGLISH",
            "fCMiscellaneousState": {"ecoLevel": 255},
            "dwywDataToDryer": {
                "tdCloudTte": 95,
                "wmLoadMoisture": 55,
                "wmLoadWeight": 4100,
            },
            "networkInterface": {
                "linkQualityIndicator": "EXCELLENT",
                "otaState": "IDLE",
            },
        }
    )

    await setup_integration(hass, mock_config_entry)

    total_cycles = hass.states.get("sensor.dryer_total_cycles")
    assert total_cycles.state == "420"
    assert total_cycles.attributes["state_class"] == "total_increasing"

    total_steam = hass.states.get("sensor.dryer_total_steam_cycles")
    assert total_steam.state == "12"
    assert total_steam.attributes["state_class"] == "total_increasing"

    work_time = hass.states.get("sensor.dryer_total_working_time")
    assert work_time.attributes["state_class"] == "total_increasing"

    for weight_id, expected in (
        ("sensor.dryer_load_weight", "3500"),
        ("sensor.dryer_measured_load_weight", "3200"),
        ("sensor.dryer_nominal_load_weight", "8000"),
        ("sensor.dryer_dwyw_wash_load_weight", "4100"),
    ):
        st = hass.states.get(weight_id)
        assert st is not None
        assert st.state == expected
        assert st.attributes["state_class"] == "measurement"

    moisture = hass.states.get("sensor.dryer_dwyw_wash_load_moisture")
    assert moisture.state == "55"
    assert moisture.attributes["state_class"] == "measurement"

    # Sentinel 255 -> None -> unknown
    assert hass.states.get("sensor.dryer_eco_level").state == "unknown"
    assert hass.states.get("sensor.dryer_language").state == "english"
    assert hass.states.get("sensor.dryer_wi_fi_signal_quality").state == "excellent"
    assert hass.states.get("sensor.dryer_ota_state").state == "idle"


@pytest.mark.parametrize("appliance_fixture", ["dish_washer"])
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_dw_extended_lts_and_score_sensors(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test DW 4 LTS sensors (scores without '/ 7' unit) and diagnostic telemetry."""
    appliance_id = get_appliance_id("dish_washer")
    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"].update(
        {
            "totalCycleCounter": 250,
            "condTwoSoil": "NORMAL",
            "applianceCareAndMaintenance0": {"1": {"threshold": 50}},
            "networkInterface": {"linkQualityIndicator": "GOOD", "otaState": "IDLE"},
        }
    )
    state.properties["reported"]["userSelections"].update(
        {"ecoScore": 6, "energyScore": 5, "waterScore": 7}
    )

    await setup_integration(hass, mock_config_entry)

    cycles = hass.states.get("sensor.dish_washer_total_cycles")
    assert cycles.state == "250"
    assert cycles.attributes["state_class"] == "total_increasing"

    for score_id, expected in (
        ("sensor.dish_washer_eco_score", "6"),
        ("sensor.dish_washer_energy_score", "5"),
        ("sensor.dish_washer_water_score", "7"),
    ):
        st = hass.states.get(score_id)
        assert st.state == expected
        assert st.attributes["state_class"] == "measurement"
        assert "unit_of_measurement" not in st.attributes

    assert hass.states.get("sensor.dish_washer_soil_level").state == "normal"
    assert hass.states.get("sensor.dish_washer_maintenance_threshold").state == "50"


@pytest.mark.parametrize("appliance_fixture", ["supex_structured_oven"])
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_so_extended_enum_and_lts_sensors(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test SO water_tank_level, process_phase, read-only temperature_unit, and LTS temps."""
    appliance_id = get_appliance_id("supex_structured_oven")
    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"]["upperOven"].update(
        {
            "waterTankLevel": "STEAM_TANK_EMPTY",
            "processPhase": "PREHEATING",
        }
    )

    await setup_integration(hass, mock_config_entry)

    assert (
        hass.states.get("sensor.supex_oven_upper_cavity_water_tank_level").state
        == "steam_tank_empty"
    )
    assert (
        hass.states.get("sensor.supex_oven_upper_cavity_process_phase").state
        == "preheating"
    )
    temp = hass.states.get("sensor.supex_oven_upper_cavity_current_temperature")
    assert temp.attributes["device_class"] == "temperature"
    assert temp.attributes["state_class"] == "measurement"
    assert temp.attributes["unit_of_measurement"] == "°C"


@pytest.mark.parametrize("appliance_fixture", ["tumble_dryer"])
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_td_extended_lts_and_diagnostic_sensors(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test TD 8 LTS sensors, eco_level 255->unknown, and DWYW/network sensors."""
    appliance_id = get_appliance_id("tumble_dryer")
    app_data = (await appliances.get_appliance_data())[0]
    app_data.details.capabilities["fCMiscellaneousState/ecoLevel"] = {
        "access": "read",
        "type": "int",
    }
    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"].update(
        {
            "totalCycleCounter": 42,
            "totalSteamCycleCounter": 7,
            "applianceTotalWorkingTime": 36000,
            "fcOptisenseLoadWeight": 3500,
            "measuredLoadWeight": 3400,
            "dryingNominalLoadWeight": 8000,
            "minFinishInTime": 7200,
            "language": "ENGLISH",
            "fCMiscellaneousState": {"ecoLevel": 255},
            "networkInterface": {
                "linkQualityIndicator": "EXCELLENT",
                "otaState": "IDLE",
            },
            "dwywDataToDryer": {
                "tdCloudTte": 95,
                "wmLoadMoisture": 62,
                "wmLoadWeight": 3200,
            },
        }
    )

    await setup_integration(hass, mock_config_entry)

    assert hass.states.get("sensor.dryer_total_cycles").state == "42"
    assert hass.states.get("sensor.dryer_total_cycles").attributes["state_class"] == "total_increasing"
    assert hass.states.get("sensor.dryer_total_steam_cycles").state == "7"
    assert hass.states.get("sensor.dryer_total_steam_cycles").attributes["state_class"] == "total_increasing"
    wt = hass.states.get("sensor.dryer_total_working_time")
    assert wt is not None
    assert wt.attributes["state_class"] == "total_increasing"
    assert hass.states.get("sensor.dryer_load_weight").state == "3500"
    assert hass.states.get("sensor.dryer_load_weight").attributes["state_class"] == "measurement"
    assert hass.states.get("sensor.dryer_measured_load_weight").state == "3400"
    assert hass.states.get("sensor.dryer_nominal_load_weight").state == "8000"
    assert hass.states.get("sensor.dryer_dwyw_wash_load_moisture").state == "62"
    assert hass.states.get("sensor.dryer_dwyw_wash_load_moisture").attributes["state_class"] == "measurement"
    assert hass.states.get("sensor.dryer_dwyw_wash_load_weight").state == "3200"
    assert hass.states.get("sensor.dryer_dwyw_estimated_drying_time").state == "95"
    assert hass.states.get("sensor.dryer_eco_level").state == "unknown"
    assert hass.states.get("sensor.dryer_wi_fi_signal_quality").state == "excellent"
    assert hass.states.get("sensor.dryer_ota_state").state == "idle"


@pytest.mark.parametrize("appliance_fixture", ["dish_washer"])
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_dw_extended_lts_and_diagnostic_sensors(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test DW 4 LTS sensors (no '/ 7' unit), soil_level, and maintenance_1_threshold."""
    appliance_id = get_appliance_id("dish_washer")
    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"].update(
        {
            "totalCycleCounter": 120,
            "condTwoSoil": "MEDIUM",
            "applianceCareAndMaintenance0": {"1": {"threshold": 60}},
        }
    )
    state.properties["reported"]["userSelections"].update(
        {"ecoScore": 6, "energyScore": 5, "waterScore": 7}
    )

    await setup_integration(hass, mock_config_entry)

    assert hass.states.get("sensor.dish_washer_total_cycles").state == "120"
    assert hass.states.get("sensor.dish_washer_total_cycles").attributes["state_class"] == "total_increasing"
    for score_id, expected in (
        ("sensor.dish_washer_eco_score", "6"),
        ("sensor.dish_washer_energy_score", "5"),
        ("sensor.dish_washer_water_score", "7"),
    ):
        st = hass.states.get(score_id)
        assert st is not None
        assert st.state == expected
        assert st.attributes["state_class"] == "measurement"
        assert "unit_of_measurement" not in st.attributes

    assert hass.states.get("sensor.dish_washer_soil_level").state == "medium"
    assert hass.states.get("sensor.dish_washer_maintenance_threshold").state == "60"


@pytest.mark.parametrize("appliance_fixture", ["supex_structured_oven"])
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_so_extended_sensors(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test SO water_tank_level, process_phase, and read-only temperature_unit."""
    appliance_id = get_appliance_id("supex_structured_oven")
    app_data = (await appliances.get_appliance_data())[0]
    app_data.details.capabilities["temperatureRepresentation"] = {"access": "read"}
    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"]["temperatureRepresentation"] = "CELSIUS"
    state.properties["reported"]["upperOven"]["waterTankLevel"] = "OK"
    state.properties["reported"]["upperOven"]["processPhase"] = "HEATING"

    await setup_integration(hass, mock_config_entry)

    assert hass.states.get("sensor.supex_oven_upper_cavity_water_tank_level").state == "ok"
    assert hass.states.get("sensor.supex_oven_upper_cavity_process_phase").state == "heating"
    assert hass.states.get("sensor.supex_oven_temperature_unit").state == "celsius"
