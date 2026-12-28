"""Binary sensor tests of Electrolux integration."""

from collections.abc import Generator
from unittest.mock import AsyncMock, patch

import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    snapshot_platform,
)
from syrupy.assertion import SnapshotAssertion

from homeassistant.const import STATE_OFF, STATE_ON, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from . import get_appliance_id, setup_integration


@pytest.fixture(autouse=True)
def override_platforms() -> Generator[None]:
    """Override PLATFORMS."""
    with patch(
        "custom_components.electrolux_pro.PLATFORMS", [Platform.BINARY_SENSOR]
    ):
        yield


@pytest.mark.usefixtures("appliances")
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_binary_sensor(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test states of the sensor."""
    await setup_integration(hass, mock_config_entry)
    await snapshot_platform(hass, entity_registry, snapshot, mock_config_entry.entry_id)


@pytest.mark.parametrize("appliance_fixture", ["dish_washer"])
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_dishwasher_extended_binary_sensors_and_alerts(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test DW maintenance alerts, lean alert sensor, eco_mode, and diagnostics."""
    appliance_id = get_appliance_id("dish_washer")
    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"]["alerts"] = [
        {"code": "DISH_ALARM_SALT_MISSING"},
        {"code": "DISH_ALARM_RINSE_AID_LOW"},
    ]
    state.properties["reported"]["miscellaneousState"] = {"ecoMode": True}
    state.properties["reported"]["applianceCareAndMaintenance0"] = {
        "1": {"occured": True}
    }
    state.properties["reported"]["preSelectLast"] = False

    await setup_integration(hass, mock_config_entry)

    alert = hass.states.get("binary_sensor.dish_washer_alert")
    assert alert is not None
    assert alert.state == STATE_ON
    assert alert.attributes["active_alerts"] == [
        "DISH_ALARM_SALT_MISSING",
        "DISH_ALARM_RINSE_AID_LOW",
    ]
    assert hass.states.get("binary_sensor.dish_washer_salt_missing").state == STATE_ON
    assert hass.states.get("binary_sensor.dish_washer_rinse_aid_low").state == STATE_ON
    assert hass.states.get("binary_sensor.dish_washer_eco_mode").state == STATE_ON
    assert hass.states.get("binary_sensor.dish_washer_maintenance_due").state == STATE_ON
    assert hass.states.get("binary_sensor.dish_washer_pre_select_last_program").state == STATE_OFF


@pytest.mark.parametrize("appliance_fixture", ["supex_structured_oven"])
async def test_so_extended_binary_sensors(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test SO cleaning/descaling reminders, water_tray, and preheat_complete."""
    appliance_id = get_appliance_id("supex_structured_oven")
    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"]["cleaningReminder"] = True
    state.properties["reported"]["descalingReminderState"] = "ACTIVE_NOT_BLOCKING"
    state.properties["reported"]["upperOven"]["waterTrayInsertionState"] = "INSERTED"
    state.properties["reported"]["upperOven"]["preheatComplete"] = "PRE_HEAT_COMPLETED"

    await setup_integration(hass, mock_config_entry)

    assert hass.states.get("binary_sensor.supex_oven_cleaning_reminder").state == STATE_ON
    assert hass.states.get("binary_sensor.supex_oven_descaling_reminder").state == STATE_ON
    assert hass.states.get("binary_sensor.supex_oven_upper_cavity_water_tray").state == STATE_ON
    assert hass.states.get("binary_sensor.supex_oven_upper_cavity_preheat_complete").state == STATE_ON
    alert = hass.states.get("binary_sensor.supex_oven_alert")
    assert alert is not None
    assert alert.state == STATE_OFF
    assert alert.attributes["active_alerts"] == []


@pytest.mark.parametrize("appliance_fixture", ["tumble_dryer"])
@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_td_extended_binary_sensors(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test TD refresh_program, remote_notification_pending, and DWYW flags."""
    appliance_id = get_appliance_id("tumble_dryer")
    state = await appliances.get_appliance_state(appliance_id)
    state.connectionState = "connected"
    state.properties["reported"]["userSelections"]["refresh"] = True
    state.properties["reported"]["remoteNotificationPending"] = True
    state.properties["reported"]["dwywDataToDryer"] = {
        "tdEcpOverload": True,
        "wmLoadError": False,
    }

    await setup_integration(hass, mock_config_entry)

    assert hass.states.get("binary_sensor.dryer_refresh_program").state == STATE_ON
    assert hass.states.get("binary_sensor.dryer_remote_notification_pending").state == STATE_ON
    assert hass.states.get("binary_sensor.dryer_dwyw_load_overload").state == STATE_ON
    assert hass.states.get("binary_sensor.dryer_dwyw_wash_load_error").state == STATE_OFF
