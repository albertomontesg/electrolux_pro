"""Switch entity for Electrolux Integration."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, override

from electrolux_group_developer_sdk.client.appliances.appliance_data import (
    ApplianceData,
)
from electrolux_group_developer_sdk.client.appliances.dw_appliance import DWAppliance
from electrolux_group_developer_sdk.client.appliances.hb_appliance import HBAppliance
from electrolux_group_developer_sdk.client.appliances.so_appliance import SOAppliance
from electrolux_group_developer_sdk.client.appliances.td_appliance import TDAppliance
from electrolux_group_developer_sdk.constants import (
    RC_ENABLED,
    RC_NOT_SAFETY_RELEVANT_ENABLED,
)
from electrolux_group_developer_sdk.feature_constants import CHILD_LOCK

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .coordinator import ElectroluxConfigEntry, ElectroluxDataUpdateCoordinator
from .entity import ElectroluxBaseEntity
from .entity_helper import async_setup_entities_helper

PARALLEL_UPDATES = 1

type SwitchAppliance = HBAppliance | SOAppliance | TDAppliance | DWAppliance


@dataclass(frozen=True, kw_only=True)
class ElectroluxSwitchDescription[T: SwitchAppliance](SwitchEntityDescription):
    """Custom switch description for Electrolux switches."""

    exists_fn: Callable[[T], bool]
    value_fn: Callable[[T], bool | None]
    turn_on_fn: Callable[[T], dict[str, Any]]
    turn_off_fn: Callable[[T], dict[str, Any]] | None = None
    remote_control_required: bool = False


HOB_ELECTROLUX_SWITCHES: tuple[ElectroluxSwitchDescription[HBAppliance], ...] = (
    ElectroluxSwitchDescription[HBAppliance](
        key="child_lock",
        translation_key="child_lock",
        entity_category=EntityCategory.CONFIG,
        exists_fn=lambda appliance: appliance.is_feature_supported(CHILD_LOCK),
        value_fn=lambda appliance: appliance.get_current_child_lock(),
        turn_on_fn=lambda appliance: appliance.get_enable_child_lock_command(),
        remote_control_required=True,
    ),
)

STRUCTURED_OVEN_ELECTROLUX_SWITCHES: tuple[
    ElectroluxSwitchDescription[SOAppliance], ...
] = (
    ElectroluxSwitchDescription[SOAppliance](
        key="child_lock",
        translation_key="child_lock",
        entity_category=EntityCategory.CONFIG,
        exists_fn=lambda appliance: (
            appliance.is_capability_writable("childLock")
            or appliance.get_child_lock() is not None
        ),
        value_fn=lambda appliance: appliance.get_child_lock(),
        turn_on_fn=lambda appliance: appliance.get_child_lock_command(True),
        turn_off_fn=lambda appliance: appliance.get_child_lock_command(False),
        remote_control_required=True,
    ),
)

TD_ELECTROLUX_SWITCHES: tuple[ElectroluxSwitchDescription[TDAppliance], ...] = (
    ElectroluxSwitchDescription[TDAppliance](
        key="power",
        translation_key="power",
        exists_fn=lambda appliance: appliance.supports_power_control(),
        value_fn=lambda appliance: appliance.get_is_on(),
        turn_on_fn=lambda appliance: appliance.get_turn_on_command(),
        turn_off_fn=lambda appliance: appliance.get_turn_off_command(),
        remote_control_required=True,
    ),
    ElectroluxSwitchDescription[TDAppliance](
        key="eco_mode",
        translation_key="eco_mode",
        exists_fn=lambda appliance: (
            appliance.is_capability_present("userSelections", "tDEconomy_Eco")
            or appliance.get_eco_mode() is not None
        ),
        value_fn=lambda appliance: appliance.get_eco_mode(),
        turn_on_fn=lambda appliance: appliance.get_set_eco_mode_command(True),
        turn_off_fn=lambda appliance: appliance.get_set_eco_mode_command(False),
        remote_control_required=True,
    ),
    ElectroluxSwitchDescription[TDAppliance](
        key="night_mode",
        translation_key="night_mode",
        exists_fn=lambda appliance: (
            appliance.is_capability_present("userSelections", "tDEconomy_Night")
            or appliance.get_night_mode() is not None
        ),
        value_fn=lambda appliance: appliance.get_night_mode(),
        turn_on_fn=lambda appliance: appliance.get_set_night_mode_command(True),
        turn_off_fn=lambda appliance: appliance.get_set_night_mode_command(False),
        remote_control_required=True,
    ),
    ElectroluxSwitchDescription[TDAppliance](
        key="quick_mode",
        translation_key="quick_mode",
        exists_fn=lambda appliance: (
            appliance.is_capability_present("userSelections", "tDEconomy_Quick")
            or appliance.get_quick_mode() is not None
        ),
        value_fn=lambda appliance: appliance.get_quick_mode(),
        turn_on_fn=lambda appliance: appliance.get_set_quick_mode_command(True),
        turn_off_fn=lambda appliance: appliance.get_set_quick_mode_command(False),
        remote_control_required=True,
    ),
    ElectroluxSwitchDescription[TDAppliance](
        key="reverse_plus",
        translation_key="reverse_plus",
        exists_fn=lambda appliance: (
            appliance.is_capability_present("userSelections", "reversePlus")
            or appliance.get_reverse_plus() is not None
        ),
        value_fn=lambda appliance: appliance.get_reverse_plus(),
        turn_on_fn=lambda appliance: appliance.get_set_reverse_plus_command(True),
        turn_off_fn=lambda appliance: appliance.get_set_reverse_plus_command(False),
        remote_control_required=True,
    ),
    ElectroluxSwitchDescription[TDAppliance](
        key="child_lock",
        translation_key="child_lock",
        entity_category=EntityCategory.CONFIG,
        exists_fn=lambda appliance: (
            appliance.is_capability_writable("uiLockMode")
            or appliance.get_child_lock() is not None
        ),
        value_fn=lambda appliance: appliance.get_child_lock(),
        turn_on_fn=lambda appliance: appliance.get_set_child_lock_command(True),
        turn_off_fn=lambda appliance: appliance.get_set_child_lock_command(False),
        remote_control_required=True,
    ),
    ElectroluxSwitchDescription[TDAppliance](
        key="network_always_on",
        translation_key="network_always_on",
        entity_category=EntityCategory.CONFIG,
        exists_fn=lambda appliance: (
            appliance.is_capability_present("networkInterfaceAlwaysOn")
            or appliance.get_network_always_on() is not None
        ),
        value_fn=lambda appliance: appliance.get_network_always_on(),
        turn_on_fn=lambda appliance: appliance.get_set_network_always_on_command(True),
        turn_off_fn=lambda appliance: appliance.get_set_network_always_on_command(
            False
        ),
        remote_control_required=True,
    ),
)

DW_ELECTROLUX_SWITCHES: tuple[ElectroluxSwitchDescription[DWAppliance], ...] = (
    ElectroluxSwitchDescription[DWAppliance](
        key="auto_door_opener",
        translation_key="auto_door_opener",
        exists_fn=lambda appliance: (
            appliance.is_capability_present("userSelections", "autoDoorOpener")
            or appliance.get_auto_door_opener() is not None
        ),
        value_fn=lambda appliance: appliance.get_auto_door_opener(),
        turn_on_fn=lambda appliance: appliance.get_set_auto_door_opener_command(True),
        turn_off_fn=lambda appliance: appliance.get_set_auto_door_opener_command(False),
        remote_control_required=True,
    ),
    ElectroluxSwitchDescription[DWAppliance](
        key="extra_dry",
        translation_key="extra_dry",
        exists_fn=lambda appliance: (
            appliance.is_capability_present("userSelections", "xtraDryOption")
            or appliance.get_extra_dry() is not None
        ),
        value_fn=lambda appliance: appliance.get_extra_dry(),
        turn_on_fn=lambda appliance: appliance.get_set_extra_dry_command(True),
        turn_off_fn=lambda appliance: appliance.get_set_extra_dry_command(False),
        remote_control_required=True,
    ),
    ElectroluxSwitchDescription[DWAppliance](
        key="extra_power",
        translation_key="extra_power",
        exists_fn=lambda appliance: (
            appliance.is_capability_present("userSelections", "extraPowerOption")
            or appliance.get_extra_power() is not None
        ),
        value_fn=lambda appliance: appliance.get_extra_power(),
        turn_on_fn=lambda appliance: appliance.get_set_extra_power_command(True),
        turn_off_fn=lambda appliance: appliance.get_set_extra_power_command(False),
        remote_control_required=True,
    ),
    ElectroluxSwitchDescription[DWAppliance](
        key="extra_silent",
        translation_key="extra_silent",
        exists_fn=lambda appliance: (
            appliance.is_capability_present("userSelections", "extraSilentOption")
            or appliance.get_extra_silent() is not None
        ),
        value_fn=lambda appliance: appliance.get_extra_silent(),
        turn_on_fn=lambda appliance: appliance.get_set_extra_silent_command(True),
        turn_off_fn=lambda appliance: appliance.get_set_extra_silent_command(False),
        remote_control_required=True,
    ),
    ElectroluxSwitchDescription[DWAppliance](
        key="glass_care",
        translation_key="glass_care",
        exists_fn=lambda appliance: (
            appliance.is_capability_present("userSelections", "glassCareOption")
            or appliance.get_glass_care() is not None
        ),
        value_fn=lambda appliance: appliance.get_glass_care(),
        turn_on_fn=lambda appliance: appliance.get_set_glass_care_command(True),
        turn_off_fn=lambda appliance: appliance.get_set_glass_care_command(False),
        remote_control_required=True,
    ),
    ElectroluxSwitchDescription[DWAppliance](
        key="one_rack",
        translation_key="one_rack",
        exists_fn=lambda appliance: (
            appliance.is_capability_present("userSelections", "oneRackOption")
            or appliance.get_one_rack() is not None
        ),
        value_fn=lambda appliance: appliance.get_one_rack(),
        turn_on_fn=lambda appliance: appliance.get_set_one_rack_command(True),
        turn_off_fn=lambda appliance: appliance.get_set_one_rack_command(False),
        remote_control_required=True,
    ),
    ElectroluxSwitchDescription[DWAppliance](
        key="sanitize",
        translation_key="sanitize",
        exists_fn=lambda appliance: (
            appliance.is_capability_present("userSelections", "sanitizeOption")
            or appliance.get_sanitize() is not None
        ),
        value_fn=lambda appliance: appliance.get_sanitize(),
        turn_on_fn=lambda appliance: appliance.get_set_sanitize_command(True),
        turn_off_fn=lambda appliance: appliance.get_set_sanitize_command(False),
        remote_control_required=True,
    ),
    ElectroluxSwitchDescription[DWAppliance](
        key="spray_zone",
        translation_key="spray_zone",
        exists_fn=lambda appliance: (
            appliance.is_capability_present("userSelections", "sprayZoneOption")
            or appliance.is_capability_present("userSelections", "SprayZoneOption")
            or appliance.get_spray_zone() is not None
        ),
        value_fn=lambda appliance: appliance.get_spray_zone(),
        turn_on_fn=lambda appliance: appliance.get_set_spray_zone_command(True),
        turn_off_fn=lambda appliance: appliance.get_set_spray_zone_command(False),
        remote_control_required=True,
    ),
    ElectroluxSwitchDescription[DWAppliance](
        key="zone_clean",
        translation_key="zone_clean",
        exists_fn=lambda appliance: (
            appliance.is_capability_present("userSelections", "zoneCleanOption")
            or appliance.get_zone_clean() is not None
        ),
        value_fn=lambda appliance: appliance.get_zone_clean(),
        turn_on_fn=lambda appliance: appliance.get_set_zone_clean_command(True),
        turn_off_fn=lambda appliance: appliance.get_set_zone_clean_command(False),
        remote_control_required=True,
    ),
    ElectroluxSwitchDescription[DWAppliance](
        key="key_tone",
        translation_key="key_tone",
        entity_category=EntityCategory.CONFIG,
        exists_fn=lambda appliance: (
            appliance.is_capability_present("keyTone")
            or appliance.get_key_tone() is not None
        ),
        value_fn=lambda appliance: appliance.get_key_tone(),
        turn_on_fn=lambda appliance: appliance.get_set_key_tone_command(True),
        turn_off_fn=lambda appliance: appliance.get_set_key_tone_command(False),
        remote_control_required=True,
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

    if isinstance(appliance_data, HBAppliance):
        entities.extend(
            ElectroluxSwitch(appliance_data, coordinator, description)
            for description in HOB_ELECTROLUX_SWITCHES
            if description.exists_fn(appliance_data)
        )

    if isinstance(appliance_data, SOAppliance):
        entities.extend(
            ElectroluxSwitch(appliance_data, coordinator, description)
            for description in STRUCTURED_OVEN_ELECTROLUX_SWITCHES
            if description.exists_fn(appliance_data)
        )

    if isinstance(appliance_data, TDAppliance):
        entities.extend(
            ElectroluxSwitch(appliance_data, coordinator, description)
            for description in TD_ELECTROLUX_SWITCHES
            if description.exists_fn(appliance_data)
        )

    if isinstance(appliance_data, DWAppliance):
        entities.extend(
            ElectroluxSwitch(appliance_data, coordinator, description)
            for description in DW_ELECTROLUX_SWITCHES
            if description.exists_fn(appliance_data)
        )

    return entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ElectroluxConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set Switch entity for Electrolux Integration."""
    await async_setup_entities_helper(
        hass, entry, async_add_entities, build_entities_for_appliance
    )


class ElectroluxSwitch[T: SwitchAppliance](ElectroluxBaseEntity[T], SwitchEntity):
    """Representation of a generic switch for Electrolux appliances."""

    entity_description: ElectroluxSwitchDescription[T]

    def __init__(
        self,
        appliance_data: T,
        coordinator: ElectroluxDataUpdateCoordinator,
        description: ElectroluxSwitchDescription[T],
    ) -> None:
        """Initialize the switch."""
        super().__init__(
            appliance_data,
            coordinator,
            description.key,
        )
        self.entity_description = description

    @override
    def _update_attr_state(self) -> bool:
        new_value = self.entity_description.value_fn(self._appliance_data)
        if self._attr_is_on != new_value:
            self._attr_is_on = new_value
            return True

        return False

    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the switch on."""
        self._check_remote_control_enabled()
        await self._async_send_command(self.entity_description.turn_on_fn)

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the switch off."""
        turn_off_fn = self.entity_description.turn_off_fn
        if turn_off_fn is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="unsupported_operation",
            )
        self._check_remote_control_enabled()
        await self._async_send_command(turn_off_fn)

    async def _async_send_command(
        self, command_fn: Callable[[T], dict[str, Any]]
    ) -> None:
        command = command_fn(self._appliance_data)
        await self.coordinator.send_command(command)

    def _check_remote_control_enabled(self) -> None:
        if (
            self.entity_description.remote_control_required
            and self._appliance_data.get_current_remote_control()
            not in (RC_ENABLED, RC_NOT_SAFETY_RELEVANT_ENABLED)
        ):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="remote_control_disabled"
            )
