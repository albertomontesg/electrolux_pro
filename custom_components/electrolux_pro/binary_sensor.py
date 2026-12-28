"""Binary sensor entity for Electrolux Integration."""

from collections.abc import Callable
from dataclasses import dataclass
import logging
from typing import TYPE_CHECKING, Any, TypeVar, override

from electrolux_group_developer_sdk.client.appliances.ac_appliance import ACAppliance
from electrolux_group_developer_sdk.client.appliances.ap_appliance import APAppliance
from electrolux_group_developer_sdk.client.appliances.appliance_data import (
    ApplianceData,
)
from electrolux_group_developer_sdk.client.appliances.cr_appliance import CRAppliance
from electrolux_group_developer_sdk.client.appliances.dam_ac_appliance import (
    DAMACAppliance,
)
from electrolux_group_developer_sdk.client.appliances.dh_appliance import DHAppliance
from electrolux_group_developer_sdk.client.appliances.dw_appliance import DWAppliance
from electrolux_group_developer_sdk.client.appliances.hb_appliance import HBAppliance
from electrolux_group_developer_sdk.client.appliances.hd_appliance import HDAppliance
from electrolux_group_developer_sdk.client.appliances.ov_appliance import OVAppliance
from electrolux_group_developer_sdk.client.appliances.rvc_appliance import RVCAppliance
from electrolux_group_developer_sdk.client.appliances.so_appliance import SOAppliance
from electrolux_group_developer_sdk.client.appliances.td_appliance import TDAppliance
from electrolux_group_developer_sdk.client.appliances.wd_appliance import WDAppliance
from electrolux_group_developer_sdk.client.appliances.wm_appliance import WMAppliance
from electrolux_group_developer_sdk.feature_constants import (
    DOOR_STATE,
    DRAWER_STATUS,
    FOOD_PROBE_STATE,
    HOOD_AUTO_SWITCH_OFF_EVENT,
    HOOD_FILTER_CHARC_ENABLE,
    UI_LOCK_MODE,
    ZONE_HOB_POT_DETECTED,
)

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.components.binary_sensor.const import BinarySensorDeviceClass
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .cloud_device import build_cloud_entities
from .coordinator import ElectroluxConfigEntry, ElectroluxDataUpdateCoordinator
from .entity import ElectroluxBaseEntity
from .entity_helper import async_setup_entities_helper
from .util import convert_to_snake_case

_LOGGER = logging.getLogger(__name__)

PARALLEL_UPDATES = 0

T = TypeVar("T", bound=ApplianceData)


@dataclass(frozen=True, kw_only=True)
class ElectroluxBinarySensorDescription[T = ApplianceData](
    BinarySensorEntityDescription
):
    """Custom binary sensor description for Electrolux sensors."""

    exists_fn: Callable[[T], bool] = lambda appliance: True
    value_fn: Callable[[T], Any]
    mapping: dict[Any, bool] | None = None


@dataclass(frozen=True, kw_only=True)
class ElectroluxSubmoduleBinarySensorDescription[T = ApplianceData](
    BinarySensorEntityDescription
):
    """Custom binary sensor description for Electrolux appliance submodule sensors."""

    exists_fn: Callable[[T, str], bool] = lambda appliance, submodule: True
    value_fn: Callable[[T, str], Any]
    mapping: dict[Any, bool] | None = None


def _connection_state_value_fn(appliance: ApplianceData) -> str:
    if TYPE_CHECKING:
        assert appliance.state

    return appliance.state.connectionState


GENERAL_ELECTROLUX_SENSORS: tuple[ElectroluxBinarySensorDescription, ...] = (
    ElectroluxBinarySensorDescription(
        key="connection_state",
        translation_key="connection_state",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_connection_state_value_fn,
        mapping={"connected": True, "disconnected": False},
    ),
)

HOB_ELECTROLUX_SENSORS: tuple[ElectroluxBinarySensorDescription[HBAppliance], ...] = (
    ElectroluxBinarySensorDescription(
        key="ui_lock_mode",
        translation_key="ui_lock_mode",
        device_class=BinarySensorDeviceClass.LOCK,
        entity_category=EntityCategory.DIAGNOSTIC,
        exists_fn=lambda appliance: appliance.is_feature_supported(UI_LOCK_MODE),
        value_fn=lambda appliance: appliance.get_current_ui_lock_mode(),
        mapping={True: False, False: True},
    ),
)

HOB_ZONE_ELECTROLUX_SENSORS: tuple[
    ElectroluxSubmoduleBinarySensorDescription[HBAppliance], ...
] = (
    ElectroluxSubmoduleBinarySensorDescription[HBAppliance](
        key="pot_detected",
        translation_key="pot_detected",
        value_fn=lambda appliance, hob_zone: (
            appliance.get_current_zone_hob_pot_detected(hob_zone)
        ),
        exists_fn=lambda appliance, hob_zone: appliance.is_hob_zone_feature_supported(
            hob_zone, ZONE_HOB_POT_DETECTED
        ),
    ),
)

HOOD_ELECTROLUX_SENSORS: tuple[ElectroluxBinarySensorDescription[HDAppliance], ...] = (
    ElectroluxBinarySensorDescription(
        key="drawer_status",
        translation_key="drawer_status",
        exists_fn=lambda appliance: appliance.is_feature_supported(DRAWER_STATUS),
        value_fn=lambda appliance: appliance.get_current_drawer_status(),
    ),
    ElectroluxBinarySensorDescription(
        key="hood_auto_switch_off_event",
        translation_key="hood_auto_switch_off_event",
        entity_category=EntityCategory.DIAGNOSTIC,
        exists_fn=lambda appliance: appliance.is_feature_supported(
            HOOD_AUTO_SWITCH_OFF_EVENT
        ),
        value_fn=lambda appliance: appliance.get_current_hood_auto_switch_off_event(),
    ),
    ElectroluxBinarySensorDescription(
        key="hood_filter_charcoal_enabled",
        translation_key="hood_filter_charcoal_enabled",
        entity_category=EntityCategory.DIAGNOSTIC,
        exists_fn=lambda appliance: appliance.is_feature_supported(
            HOOD_FILTER_CHARC_ENABLE
        ),
        value_fn=lambda appliance: appliance.get_current_hood_filter_charc_enable(),
        mapping={"on": True, "off": False},
    ),
)

CARE_ELECTROLUX_SENSORS: tuple[
    ElectroluxBinarySensorDescription[
        DWAppliance | TDAppliance | WDAppliance | WMAppliance
    ],
    ...,
] = (
    ElectroluxBinarySensorDescription(
        key="door_state",
        translation_key="door_state",
        device_class=BinarySensorDeviceClass.DOOR,
        exists_fn=lambda appliance: appliance.is_feature_supported(DOOR_STATE),
        value_fn=lambda appliance: appliance.get_current_door_state(),
        mapping={"closed": False, "open": True},
    ),
    ElectroluxBinarySensorDescription(
        key="ui_lock_mode",
        translation_key="ui_lock_mode",
        device_class=BinarySensorDeviceClass.LOCK,
        entity_category=EntityCategory.DIAGNOSTIC,
        exists_fn=lambda appliance: appliance.is_feature_supported(UI_LOCK_MODE),
        value_fn=lambda appliance: appliance.get_current_ui_lock_mode(),
        mapping={True: False, False: True},
    ),
)

OVEN_ELECTROLUX_SENSORS: tuple[ElectroluxBinarySensorDescription[OVAppliance], ...] = (
    ElectroluxBinarySensorDescription(
        key="door_state",
        translation_key="door_state",
        device_class=BinarySensorDeviceClass.DOOR,
        exists_fn=lambda appliance: appliance.is_feature_supported(DOOR_STATE),
        value_fn=lambda appliance: appliance.get_current_door_state(),
        mapping={"closed": False, "open": True},
    ),
    ElectroluxBinarySensorDescription(
        key="food_probe_state",
        translation_key="food_probe_state",
        exists_fn=lambda appliance: appliance.is_feature_supported(FOOD_PROBE_STATE),
        value_fn=lambda appliance: appliance.get_current_food_probe_insertion_state(),
        mapping={"inserted": True, "not_inserted": False},
    ),
)

STRUCTURED_OVEN_CAVITY_ELECTROLUX_SENSORS: tuple[
    ElectroluxSubmoduleBinarySensorDescription[SOAppliance], ...
] = (
    ElectroluxSubmoduleBinarySensorDescription[SOAppliance](
        key="door_state",
        translation_key="door_state",
        device_class=BinarySensorDeviceClass.DOOR,
        exists_fn=lambda appliance, cavity: appliance.is_cavity_feature_supported(
            cavity, DOOR_STATE
        ),
        value_fn=lambda appliance, cavity: appliance.get_current_cavity_door_state(
            cavity
        ),
        mapping={"closed": False, "open": True},
    ),
    ElectroluxSubmoduleBinarySensorDescription(
        key="food_probe_state",
        translation_key="food_probe_state",
        exists_fn=lambda appliance, cavity: appliance.is_cavity_feature_supported(
            cavity, FOOD_PROBE_STATE
        ),
        value_fn=lambda appliance, cavity: (
            appliance.get_current_cavity_food_probe_insertion_state(cavity)
        ),
        mapping={"inserted": True, "not_inserted": False},
    ),
    ElectroluxSubmoduleBinarySensorDescription(
        key="water_tray",
        translation_key="water_tray",
        device_class=BinarySensorDeviceClass.PLUG,
        exists_fn=lambda appliance, cavity: (
            appliance.is_capability_present(cavity, "waterTrayInsertionState")
            or appliance.get_cavity_water_tray_inserted(cavity) is not None
        ),
        value_fn=lambda appliance, cavity: appliance.get_cavity_water_tray_inserted(
            cavity
        ),
    ),
    ElectroluxSubmoduleBinarySensorDescription(
        key="preheat_complete",
        translation_key="preheat_complete",
        exists_fn=lambda appliance, cavity: (
            appliance.is_capability_present(cavity, "preheatComplete")
            or appliance.get_cavity_preheat_complete(cavity) is not None
        ),
        value_fn=lambda appliance, cavity: appliance.get_cavity_preheat_complete(
            cavity
        ),
    ),
)

STRUCTURED_OVEN_ELECTROLUX_SENSORS: tuple[
    ElectroluxBinarySensorDescription[SOAppliance], ...
] = (
    ElectroluxBinarySensorDescription(
        key="cleaning_reminder",
        translation_key="cleaning_reminder",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
        exists_fn=lambda appliance: (
            appliance.is_capability_present("cleaningReminder")
            or appliance.get_cleaning_reminder() is not None
        ),
        value_fn=lambda appliance: appliance.get_cleaning_reminder(),
    ),
    ElectroluxBinarySensorDescription(
        key="descaling_reminder",
        translation_key="descaling_reminder",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
        exists_fn=lambda appliance: (
            appliance.is_capability_present("descalingReminderState")
            or appliance.get_descaling_reminder() is not None
        ),
        value_fn=lambda appliance: appliance.get_descaling_reminder(),
    ),
)

TD_ELECTROLUX_SENSORS: tuple[ElectroluxBinarySensorDescription[TDAppliance], ...] = (
    ElectroluxBinarySensorDescription(
        key="refresh_program",
        translation_key="refresh_program",
        exists_fn=lambda appliance: (
            appliance.is_capability_present("userSelections", "refresh")
            or appliance.get_refresh_program() is not None
        ),
        value_fn=lambda appliance: appliance.get_refresh_program(),
    ),
    ElectroluxBinarySensorDescription(
        key="remote_notification_pending",
        translation_key="remote_notification_pending",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        exists_fn=lambda appliance: (
            appliance.is_capability_present("remoteNotificationPending")
            or appliance.get_remote_notification_pending() is not None
        ),
        value_fn=lambda appliance: appliance.get_remote_notification_pending(),
    ),
    ElectroluxBinarySensorDescription(
        key="dwyw_load_overload_flag",
        translation_key="dwyw_load_overload_flag",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        exists_fn=lambda appliance: (
            appliance.is_capability_present("dwywDataToDryer", "tdEcpOverload")
            or appliance.get_dwyw_load_overload_flag() is not None
        ),
        value_fn=lambda appliance: appliance.get_dwyw_load_overload_flag(),
    ),
    ElectroluxBinarySensorDescription(
        key="dwyw_wash_load_error",
        translation_key="dwyw_wash_load_error",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        exists_fn=lambda appliance: (
            appliance.is_capability_present("dwywDataToDryer", "wmLoadError")
            or appliance.get_dwyw_wash_load_error() is not None
        ),
        value_fn=lambda appliance: appliance.get_dwyw_wash_load_error(),
    ),
)

DW_ELECTROLUX_SENSORS: tuple[ElectroluxBinarySensorDescription[DWAppliance], ...] = (
    ElectroluxBinarySensorDescription(
        key="salt_missing",
        translation_key="salt_missing",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
        exists_fn=lambda appliance: (
            appliance.is_capability_present("alerts") or appliance.is_salt_missing()
        ),
        value_fn=lambda appliance: appliance.is_salt_missing(),
    ),
    ElectroluxBinarySensorDescription(
        key="rinse_aid_low",
        translation_key="rinse_aid_low",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
        exists_fn=lambda appliance: (
            appliance.is_capability_present("alerts") or appliance.is_rinse_aid_low()
        ),
        value_fn=lambda appliance: appliance.is_rinse_aid_low(),
    ),
    ElectroluxBinarySensorDescription(
        key="eco_mode",
        translation_key="eco_mode",
        exists_fn=lambda appliance: (
            appliance.is_capability_present("miscellaneousState", "ecoMode")
            or appliance.get_eco_mode() is not None
        ),
        value_fn=lambda appliance: appliance.get_eco_mode(),
    ),
    ElectroluxBinarySensorDescription(
        key="maintenance_1_occurred",
        translation_key="maintenance_1_occurred",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        exists_fn=lambda appliance: (
            appliance.is_capability_present(
                "applianceCareAndMaintenance0", "1", "occured"
            )
            or appliance.get_maintenance_1_occurred() is not None
        ),
        value_fn=lambda appliance: appliance.get_maintenance_1_occurred(),
    ),
    ElectroluxBinarySensorDescription(
        key="pre_select_last",
        translation_key="pre_select_last",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        exists_fn=lambda appliance: (
            appliance.is_capability_present("preSelectLast")
            or appliance.get_pre_select_last() is not None
        ),
        value_fn=lambda appliance: appliance.get_pre_select_last(),
    ),
)

ALERT_BINARY_SENSOR_DESCRIPTION = BinarySensorEntityDescription(
    key="alert",
    translation_key="alert",
    device_class=BinarySensorDeviceClass.PROBLEM,
    entity_category=EntityCategory.DIAGNOSTIC,
)

REFRIGERATOR_GENERIC_ELECTROLUX_SENSORS: tuple[
    ElectroluxBinarySensorDescription[CRAppliance], ...
] = (
    ElectroluxBinarySensorDescription(
        key="ui_lock_mode",
        translation_key="ui_lock_mode",
        device_class=BinarySensorDeviceClass.LOCK,
        entity_category=EntityCategory.DIAGNOSTIC,
        exists_fn=lambda appliance: appliance.is_feature_supported(UI_LOCK_MODE),
        value_fn=lambda appliance: appliance.get_current_ui_lock_mode(),
        mapping={True: False, False: True},
    ),
)

FREEZER_FRIDGE_ICE_MAKER_EXTRA_CAVITY_ELECTROLUX_SENSORS: tuple[
    ElectroluxSubmoduleBinarySensorDescription[CRAppliance], ...
] = (
    ElectroluxSubmoduleBinarySensorDescription(
        key="door_state",
        translation_key="door_state",
        device_class=BinarySensorDeviceClass.DOOR,
        exists_fn=lambda appliance, cavity: appliance.is_cavity_feature_supported(
            cavity, DOOR_STATE
        ),
        value_fn=lambda appliance, cavity: appliance.get_current_cavity_door_state(
            cavity
        ),
        mapping={"closed": False, "open": True},
    ),
)


def build_entities_for_appliance(
    appliance_data: ApplianceData,
    coordinators: dict[str, ElectroluxDataUpdateCoordinator],
) -> list[ElectroluxBaseEntity[Any]]:
    """Return all entities for a single appliance."""
    appliance = appliance_data.appliance
    coordinator = coordinators[appliance.applianceId]
    entities: list[ElectroluxBaseEntity[Any]] = []

    if isinstance(
        appliance_data,
        (
            ACAppliance,
            APAppliance,
            CRAppliance,
            DAMACAppliance,
            DHAppliance,
            DWAppliance,
            HBAppliance,
            HDAppliance,
            OVAppliance,
            RVCAppliance,
            SOAppliance,
            TDAppliance,
            WDAppliance,
            WMAppliance,
        ),
    ):
        entities.extend(
            ElectroluxConnectivityBinarySensor(appliance_data, coordinator, description)
            if description.key == "connection_state"
            else ElectroluxSensor(appliance_data, coordinator, description)
            for description in GENERAL_ELECTROLUX_SENSORS
        )

    if isinstance(appliance_data, (SOAppliance, TDAppliance, DWAppliance)) or (
        appliance_data.is_capability_present("alerts")
    ):
        entities.append(ElectroluxAlertBinarySensor(appliance_data, coordinator))

    if isinstance(appliance_data, HBAppliance):
        entities.extend(
            ElectroluxSensor(appliance_data, coordinator, description)
            for description in HOB_ELECTROLUX_SENSORS
            if description.exists_fn(appliance_data)
        )

        entities.extend(
            ElectroluxSubmoduleSensor(
                appliance_data, coordinator, hob_zone, description
            )
            for hob_zone in appliance_data.get_available_hob_zone()
            for description in HOB_ZONE_ELECTROLUX_SENSORS
            if description.exists_fn(appliance_data, hob_zone)
        )

    if isinstance(appliance_data, HDAppliance):
        entities.extend(
            ElectroluxSensor(appliance_data, coordinator, description)
            for description in HOOD_ELECTROLUX_SENSORS
            if description.exists_fn(appliance_data)
        )

    if isinstance(appliance_data, (DWAppliance, TDAppliance, WDAppliance, WMAppliance)):
        entities.extend(
            ElectroluxSensor(appliance_data, coordinator, description)
            for description in CARE_ELECTROLUX_SENSORS
            if description.exists_fn(appliance_data)
        )

    if isinstance(appliance_data, TDAppliance):
        entities.extend(
            ElectroluxSensor(appliance_data, coordinator, description)
            for description in TD_ELECTROLUX_SENSORS
            if description.exists_fn(appliance_data)
        )

    if isinstance(appliance_data, DWAppliance):
        entities.extend(
            ElectroluxSensor(appliance_data, coordinator, description)
            for description in DW_ELECTROLUX_SENSORS
            if description.exists_fn(appliance_data)
        )

    if isinstance(appliance_data, OVAppliance):
        entities.extend(
            ElectroluxSensor(appliance_data, coordinator, description)
            for description in OVEN_ELECTROLUX_SENSORS
            if description.exists_fn(appliance_data)
        )

    if isinstance(appliance_data, SOAppliance):
        entities.extend(
            ElectroluxSensor(appliance_data, coordinator, description)
            for description in STRUCTURED_OVEN_ELECTROLUX_SENSORS
            if description.exists_fn(appliance_data)
        )
        entities.extend(
            ElectroluxSubmoduleSensor(appliance_data, coordinator, cavity, description)
            for description in STRUCTURED_OVEN_CAVITY_ELECTROLUX_SENSORS
            for cavity in appliance_data.get_supported_cavities()
            if description.exists_fn(appliance_data, cavity)
        )

    if isinstance(appliance_data, CRAppliance):
        entities.extend(
            ElectroluxSensor(appliance_data, coordinator, description)
            for description in REFRIGERATOR_GENERIC_ELECTROLUX_SENSORS
            if description.exists_fn(appliance_data)
        )

        entities.extend(
            ElectroluxSubmoduleSensor(appliance_data, coordinator, cavity, description)
            for description in FREEZER_FRIDGE_ICE_MAKER_EXTRA_CAVITY_ELECTROLUX_SENSORS
            for cavity in appliance_data.get_supported_cavities()
            if description.exists_fn(appliance_data, cavity)
        )

    return entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ElectroluxConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set binary sensor for Electrolux Integration."""
    async_add_entities(build_cloud_entities(entry))
    await async_setup_entities_helper(
        hass, entry, async_add_entities, build_entities_for_appliance
    )


class ElectroluxSensor(ElectroluxBaseEntity[T], BinarySensorEntity):
    """Representation of a generic binary sensor for Electrolux appliances."""

    entity_description: ElectroluxBinarySensorDescription[T]

    def __init__(
        self,
        appliance_data: T,
        coordinator: ElectroluxDataUpdateCoordinator,
        description: ElectroluxBinarySensorDescription[T],
    ) -> None:
        """Initialize the binary sensor."""
        super().__init__(appliance_data, coordinator, description.key)
        self.entity_description = description

    @override
    def _update_attr_state(self) -> bool:
        new_value = self._get_value()
        if self._attr_is_on != new_value:
            self._attr_is_on = new_value
            return True
        return False

    def _get_value(self) -> bool | None:
        description = self.entity_description
        entity_key = description.key
        value = description.value_fn(self._appliance_data)
        if isinstance(value, str):
            value = convert_to_snake_case(value)

        if description.mapping is not None:
            return _map_to_known_value(description.mapping, entity_key, value)

        if value is None:
            return None

        if not isinstance(value, bool):
            _LOGGER.warning(
                "A non-bool value was detected for a binary sensor of the Electrolux integration. "
                "Please report it for the integration, and include the following information: "
                'entity key="%s", reported value="%s"',
                entity_key,
                value,
            )
            return None
        return value


class ElectroluxConnectivityBinarySensor[T: ApplianceData](ElectroluxSensor[T]):
    """Connectivity sensor that remains available whenever the cloud API is reachable."""

    @property
    @override
    def available(self) -> bool:
        """Stay available so offline appliances report 'off', not 'unavailable'."""
        return super(ElectroluxBaseEntity, self).available


class ElectroluxAlertBinarySensor(ElectroluxBaseEntity[ApplianceData], BinarySensorEntity):
    """Lean PROBLEM binary sensor exposing only currently active alerts."""

    entity_description = ALERT_BINARY_SENSOR_DESCRIPTION

    def __init__(
        self,
        appliance_data: ApplianceData,
        coordinator: ElectroluxDataUpdateCoordinator,
    ) -> None:
        """Initialize the lean alert binary sensor."""
        super().__init__(appliance_data, coordinator, self.entity_description.key)
        self._active_alerts: list[str] = []
        self._attr_is_on = False
        self._attr_extra_state_attributes: dict[str, list[str]] = {
            "active_alerts": []
        }

    @override
    def _update_attr_state(self) -> bool:
        alerts = self._appliance_data.get_active_alerts()
        is_on = bool(alerts)
        if self._attr_is_on != is_on or self._active_alerts != alerts:
            self._attr_is_on = is_on
            self._active_alerts = list(alerts)
            self._attr_extra_state_attributes = {"active_alerts": list(alerts)}
            return True
        return False


class ElectroluxSubmoduleSensor(ElectroluxBaseEntity[T], BinarySensorEntity):
    """Representation of a generic binary sensor for appliance submodules."""

    entity_description: ElectroluxSubmoduleBinarySensorDescription[T]

    def __init__(
        self,
        appliance_data: T,
        coordinator: ElectroluxDataUpdateCoordinator,
        cavity: str,
        description: ElectroluxSubmoduleBinarySensorDescription[T],
    ) -> None:
        """Initialize the sensor."""
        entity_key = f"{convert_to_snake_case(cavity)}_{description.key}"
        translation_key = (
            f"{convert_to_snake_case(cavity)}_{description.translation_key}"
        )
        super().__init__(appliance_data, coordinator, entity_key)

        self._cavity = cavity
        self.entity_description = description
        self._attr_translation_key = translation_key

    @override
    def _update_attr_state(self) -> bool:
        new_value = self._get_value()
        if self._attr_is_on != new_value:
            self._attr_is_on = new_value
            return True
        return False

    def _get_value(self) -> Any:
        description = self.entity_description
        entity_key = f"{convert_to_snake_case(self._cavity)}_{description.key}"
        value = description.value_fn(self._appliance_data, self._cavity)
        if isinstance(value, str):
            value = convert_to_snake_case(value)

        if description.mapping is not None:
            return _map_to_known_value(description.mapping, entity_key, value)

        if value is None:
            return None

        if not isinstance(value, bool):
            _LOGGER.warning(
                "A non-bool value was detected for a binary sensor of the Electrolux integration. "
                "Please report it for the integration, and include the following information: "
                'entity key="%s", reported value="%s"',
                entity_key,
                value,
            )
            return None
        return value


_valid_type = str | float | int


def _map_to_known_value(
    mapping: dict[_valid_type, bool], entity_key: str, value: _valid_type
) -> bool | None:
    """Map to boolean based on mapping; log warn message if value is not found in mapping."""
    if value not in mapping:
        _LOGGER.warning(
            "An unknown value %s was reported for a binary sensor of the Electrolux integration. "
            "Please report it for the integration, and include the following information: "
            'entity key="%s", reported value="%s"',
            value,
            entity_key,
            value,
        )
    return mapping.get(value)
