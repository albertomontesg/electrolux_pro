"""Number entity for Electrolux Integration."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
import logging
from typing import Any, Concatenate, override

from electrolux_group_developer_sdk.appliance_config.cr_config import FREEZER, FRIDGE
from electrolux_group_developer_sdk.client.appliances.appliance_data import (
    ApplianceData,
)
from electrolux_group_developer_sdk.client.appliances.cr_appliance import CRAppliance
from electrolux_group_developer_sdk.client.appliances.dw_appliance import DWAppliance
from electrolux_group_developer_sdk.client.appliances.ov_appliance import OVAppliance
from electrolux_group_developer_sdk.client.appliances.so_appliance import SOAppliance
from electrolux_group_developer_sdk.client.appliances.td_appliance import TDAppliance
from electrolux_group_developer_sdk.constants import (
    CELSIUS,
    FAHRENHEIT,
    MAX,
    MIN,
    STEP,
)
from electrolux_group_developer_sdk.feature_constants import (
    TARGET_TEMPERATURE_C,
    TARGET_TEMPERATURE_F,
)

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberEntityDescription,
)
from homeassistant.const import EntityCategory, UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import ELECTROLUX_TO_HA_TEMPERATURE_UNIT
from .coordinator import ElectroluxConfigEntry, ElectroluxDataUpdateCoordinator
from .entity import ElectroluxBaseEntity
from .entity_helper import async_setup_entities_helper
from .util import convert_to_snake_case, round_to_multiple_of_step

_LOGGER = logging.getLogger(__name__)

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class ElectroluxNumberBaseDescription[T: ApplianceData, **P1 = [T], **P2 = [T]](
    NumberEntityDescription
):
    """Custom number description for Electrolux numbers."""

    exists_fn: Callable[P1, bool] = lambda *_, **__: True
    value_fn: Callable[P2, float | None]
    min_fn: Callable[P1, float]
    max_fn: Callable[P1, float]
    step_fn: Callable[P1, float]
    command_payload_fn: Callable[Concatenate[float, P2], dict[str, Any]]


@dataclass(frozen=True, kw_only=True)
class ElectroluxTemperatureNumberDescription[T: ApplianceData](
    ElectroluxNumberBaseDescription[T, [T], [T, UnitOfTemperature]]
):
    """Custom number description for Electrolux temperature numbers."""


@dataclass(frozen=True, kw_only=True)
class ElectroluxSubmoduleTemperatureNumberDescription[T: ApplianceData](
    ElectroluxNumberBaseDescription[T, [T, str], [T, str, UnitOfTemperature]]
):
    """Custom number description for Electrolux submodule temperature numbers."""


@dataclass(frozen=True, kw_only=True)
class ElectroluxGenericNumberDescription[T: ApplianceData](NumberEntityDescription):
    """Custom description for generic/duration Electrolux number entities."""

    exists_fn: Callable[[T], bool]
    value_fn: Callable[[T], float | None]
    range_fn: Callable[[T], dict[str, float | None]]
    command_payload_fn: Callable[[float, T], dict[str, Any]]
    available_fn: Callable[[T], bool] = lambda appliance: True
    default_min: float = 0.0
    default_max: float = 100.0
    default_step: float = 1.0


@dataclass(frozen=True, kw_only=True)
class ElectroluxSubmoduleGenericNumberDescription[T: ApplianceData](
    NumberEntityDescription
):
    """Custom description for submodule generic/duration Electrolux number entities."""

    exists_fn: Callable[[T, str], bool]
    value_fn: Callable[[T, str], float | None]
    range_fn: Callable[[T, str], dict[str, float | None]]
    command_payload_fn: Callable[[float, T, str], dict[str, Any]]
    available_fn: Callable[[T, str], bool] = lambda appliance, submodule: True
    default_min: float = 0.0
    default_max: float = 100.0
    default_step: float = 1.0


def _so_probe_bound(
    appliance: SOAppliance, cavity: str, key: str, default: float
) -> float:
    unit = (
        FAHRENHEIT
        if appliance.get_current_temperature_unit() == FAHRENHEIT
        else CELSIUS
    )
    bounds = appliance.get_cavity_target_food_probe_temperature_range(
        cavity, unit=unit
    )
    val = bounds.get(key)
    return float(val) if val is not None else default


OVEN_TEMPERATURE_NUMBERS: tuple[
    ElectroluxTemperatureNumberDescription[OVAppliance], ...
] = (
    ElectroluxTemperatureNumberDescription[OVAppliance](
        key="target_temperature",
        translation_key="target_temperature",
        device_class=NumberDeviceClass.TEMPERATURE,
        exists_fn=lambda appliance: appliance.is_feature_supported(
            [TARGET_TEMPERATURE_C, TARGET_TEMPERATURE_F]
        ),
        value_fn=lambda appliance, temp_unit: (
            appliance.get_current_target_temperature_c()
            if temp_unit == UnitOfTemperature.CELSIUS
            else appliance.get_current_target_temperature_f()
        ),
        min_fn=lambda appliance: appliance.get_supported_min_temp(),
        max_fn=lambda appliance: appliance.get_supported_max_temp(),
        step_fn=lambda appliance: appliance.get_supported_step_temp(),
        command_payload_fn=lambda value, appliance, temp_unit: (
            appliance.get_temperature_c_command(value)
            if temp_unit == UnitOfTemperature.CELSIUS
            else appliance.get_temperature_f_command(value)
        ),
    ),
)

STRUCTURED_OVEN_TEMPERATURE_NUMBERS: tuple[
    ElectroluxSubmoduleTemperatureNumberDescription[SOAppliance], ...
] = (
    ElectroluxSubmoduleTemperatureNumberDescription(
        key="target_temperature",
        translation_key="target_temperature",
        device_class=NumberDeviceClass.TEMPERATURE,
        exists_fn=lambda appliance, submodule: appliance.is_cavity_feature_supported(
            submodule, [TARGET_TEMPERATURE_C, TARGET_TEMPERATURE_F]
        ),
        value_fn=lambda appliance, submodule, temp_unit: (
            appliance.get_current_cavity_target_temperature_c(submodule)
            if temp_unit == UnitOfTemperature.CELSIUS
            else appliance.get_current_cavity_target_temperature_f(submodule)
        ),
        min_fn=lambda appliance, submodule: appliance.get_cavity_supported_min_temp(
            submodule
        ),
        max_fn=lambda appliance, submodule: appliance.get_cavity_supported_max_temp(
            submodule
        ),
        step_fn=lambda appliance, submodule: appliance.get_cavity_supported_step_temp(
            submodule
        ),
        command_payload_fn=lambda value, appliance, submodule, temp_unit: (
            appliance.get_temperature_c_command(submodule, value)
            if temp_unit == UnitOfTemperature.CELSIUS
            else appliance.get_temperature_f_command(submodule, value)
        ),
    ),
    ElectroluxSubmoduleTemperatureNumberDescription(
        key="target_food_probe_temperature",
        translation_key="target_food_probe_temperature",
        device_class=NumberDeviceClass.TEMPERATURE,
        exists_fn=lambda appliance, submodule: (
            appliance.is_capability_present(submodule, "targetFoodProbeTemperatureC")
            or appliance.is_capability_present(
                submodule, "targetFoodProbeTemperatureF"
            )
            or appliance.get_cavity_target_food_probe_temperature_c(submodule)
            is not None
        ),
        value_fn=lambda appliance, submodule, temp_unit: (
            appliance.get_cavity_target_food_probe_temperature_c(submodule)
            if temp_unit == UnitOfTemperature.CELSIUS
            else appliance.get_cavity_target_food_probe_temperature_f(submodule)
        ),
        min_fn=lambda appliance, submodule: _so_probe_bound(
            appliance, submodule, MIN, 30.0
        ),
        max_fn=lambda appliance, submodule: _so_probe_bound(
            appliance, submodule, MAX, 99.0
        ),
        step_fn=lambda appliance, submodule: _so_probe_bound(
            appliance, submodule, STEP, 1.0
        ),
        command_payload_fn=lambda value, appliance, submodule, temp_unit: (
            appliance.get_target_food_probe_temperature_c_command(submodule, value)
            if temp_unit == UnitOfTemperature.CELSIUS
            else appliance.get_target_food_probe_temperature_f_command(submodule, value)
        ),
    ),
)

STRUCTURED_OVEN_SUBMODULE_NUMBERS: tuple[
    ElectroluxSubmoduleGenericNumberDescription[SOAppliance], ...
] = (
    ElectroluxSubmoduleGenericNumberDescription[SOAppliance](
        key="target_duration",
        translation_key="target_duration",
        device_class=NumberDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        exists_fn=lambda appliance, cavity: (
            appliance.is_capability_present(cavity, "targetDuration")
            or appliance.get_cavity_target_duration(cavity) is not None
        ),
        value_fn=lambda appliance, cavity: appliance.get_cavity_target_duration(cavity),
        range_fn=lambda appliance, cavity: appliance.get_cavity_target_duration_range(
            cavity
        ),
        command_payload_fn=lambda value, appliance, cavity: (
            appliance.get_target_duration_command(cavity, int(round(value)))
        ),
        default_min=0.0,
        default_max=86340.0,
        default_step=60.0,
    ),
    ElectroluxSubmoduleGenericNumberDescription[SOAppliance](
        key="delayed_start",
        translation_key="delayed_start",
        device_class=NumberDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        exists_fn=lambda appliance, cavity: (
            appliance.is_capability_present(cavity, "startTime")
            or appliance.get_cavity_delayed_start(cavity) is not None
        ),
        value_fn=lambda appliance, cavity: appliance.get_cavity_delayed_start(cavity),
        range_fn=lambda appliance, cavity: appliance.get_cavity_delayed_start_range(
            cavity
        ),
        command_payload_fn=lambda value, appliance, cavity: (
            appliance.get_delayed_start_command(cavity, int(round(value)))
        ),
        default_min=0.0,
        default_max=86340.0,
        default_step=60.0,
    ),
    ElectroluxSubmoduleGenericNumberDescription[SOAppliance](
        key="reminder_time",
        translation_key="reminder_time",
        device_class=NumberDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        exists_fn=lambda appliance, cavity: (
            appliance.is_capability_present(cavity, "reminderTime")
            or appliance.get_cavity_reminder_time(cavity) is not None
        ),
        value_fn=lambda appliance, cavity: appliance.get_cavity_reminder_time(cavity),
        range_fn=lambda appliance, cavity: appliance.get_cavity_reminder_time_range(
            cavity
        ),
        command_payload_fn=lambda value, appliance, cavity: (
            appliance.get_reminder_time_command(cavity, int(round(value)))
        ),
        default_min=0.0,
        default_max=86340.0,
        default_step=60.0,
    ),
)

STRUCTURED_OVEN_ROOT_NUMBERS: tuple[
    ElectroluxGenericNumberDescription[SOAppliance], ...
] = (
    ElectroluxGenericNumberDescription[SOAppliance](
        key="sound_volume",
        translation_key="sound_volume",
        entity_category=EntityCategory.CONFIG,
        exists_fn=lambda appliance: (
            appliance.is_capability_writable("soundVolume")
            or appliance.get_sound_volume() is not None
        ),
        value_fn=lambda appliance: appliance.get_sound_volume(),
        range_fn=lambda appliance: appliance.get_sound_volume_range(),
        command_payload_fn=lambda value, appliance: appliance.get_sound_volume_command(
            int(round(value))
        ),
        default_min=0.0,
        default_max=4.0,
        default_step=1.0,
    ),
    ElectroluxGenericNumberDescription[SOAppliance](
        key="local_time_offset",
        translation_key="local_time_offset",
        device_class=NumberDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        exists_fn=lambda appliance: (
            appliance.is_capability_writable("applianceLocalTimeOffset")
            or appliance.get_local_time_offset() is not None
        ),
        value_fn=lambda appliance: appliance.get_local_time_offset(),
        range_fn=lambda appliance: appliance.get_local_time_offset_range(),
        command_payload_fn=lambda value, appliance: (
            appliance.get_local_time_offset_command(int(round(value)))
        ),
        default_min=-43200.0,
        default_max=50400.0,
        default_step=900.0,
    ),
)

TD_NUMBERS: tuple[ElectroluxGenericNumberDescription[TDAppliance], ...] = (
    ElectroluxGenericNumberDescription[TDAppliance](
        key="anti_crease",
        translation_key="anti_crease",
        device_class=NumberDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        exists_fn=lambda appliance: (
            appliance.is_capability_present("userSelections", "antiCreaseValue")
            or appliance.get_anti_crease() is not None
        ),
        value_fn=lambda appliance: appliance.get_anti_crease(),
        range_fn=lambda appliance: appliance.get_anti_crease_range(),
        command_payload_fn=lambda value, appliance: (
            appliance.get_set_anti_crease_command(int(round(value)))
        ),
        default_min=0.0,
        default_max=120.0,
        default_step=30.0,
    ),
    ElectroluxGenericNumberDescription[TDAppliance](
        key="timed_drying",
        translation_key="timed_drying",
        device_class=NumberDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        exists_fn=lambda appliance: (
            appliance.is_capability_present("userSelections", "dryingTime")
            or appliance.get_timed_drying() is not None
        ),
        value_fn=lambda appliance: appliance.get_timed_drying(),
        range_fn=lambda appliance: appliance.get_timed_drying_range(),
        command_payload_fn=lambda value, appliance: (
            appliance.get_set_timed_drying_command(int(round(value)))
        ),
        available_fn=lambda appliance: appliance.is_timed_drying_available(),
        default_min=0.0,
        default_max=180.0,
        default_step=10.0,
    ),
    ElectroluxGenericNumberDescription[TDAppliance](
        key="delayed_start",
        translation_key="delayed_start",
        device_class=NumberDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        exists_fn=lambda appliance: (
            appliance.is_capability_writable("startTime")
            or appliance.get_delayed_start() is not None
        ),
        value_fn=lambda appliance: appliance.get_delayed_start(),
        range_fn=lambda appliance: appliance.get_delayed_start_range(),
        command_payload_fn=lambda value, appliance: (
            appliance.get_set_delayed_start_command(int(round(value)))
        ),
        default_min=0.0,
        default_max=72000.0,
        default_step=1800.0,
    ),
    ElectroluxGenericNumberDescription[TDAppliance](
        key="finish_in",
        translation_key="finish_in",
        device_class=NumberDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        exists_fn=lambda appliance: (
            appliance.is_capability_writable("stopTime")
            or appliance.get_finish_in() is not None
        ),
        value_fn=lambda appliance: appliance.get_finish_in(),
        range_fn=lambda appliance: appliance.get_finish_in_range(),
        command_payload_fn=lambda value, appliance: (
            appliance.get_set_finish_in_command(int(round(value)))
        ),
        default_min=0.0,
        default_max=72000.0,
        default_step=1800.0,
    ),
    ElectroluxGenericNumberDescription[TDAppliance](
        key="memory_slot",
        translation_key="memory_slot",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        exists_fn=lambda appliance: (
            appliance.is_capability_present("userSelections", "memoryId")
            or appliance.get_memory_slot() is not None
        ),
        value_fn=lambda appliance: appliance.get_memory_slot(),
        range_fn=lambda appliance: appliance.get_memory_slot_range(),
        command_payload_fn=lambda value, appliance: (
            appliance.get_set_memory_slot_command(int(round(value)))
        ),
        default_min=0.0,
        default_max=3.0,
        default_step=1.0,
    ),
)

DW_NUMBERS: tuple[ElectroluxGenericNumberDescription[DWAppliance], ...] = (
    ElectroluxGenericNumberDescription[DWAppliance](
        key="delayed_start",
        translation_key="delayed_start",
        device_class=NumberDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        exists_fn=lambda appliance: (
            appliance.is_capability_writable("startTime")
            or appliance.get_delayed_start() is not None
        ),
        value_fn=lambda appliance: appliance.get_delayed_start(),
        range_fn=lambda appliance: appliance.get_delayed_start_range(),
        command_payload_fn=lambda value, appliance: (
            appliance.get_set_delayed_start_command(int(round(value)))
        ),
        default_min=0.0,
        default_max=86400.0,
        default_step=3600.0,
    ),
    ElectroluxGenericNumberDescription[DWAppliance](
        key="rinse_aid_level",
        translation_key="rinse_aid_level",
        entity_category=EntityCategory.CONFIG,
        exists_fn=lambda appliance: (
            appliance.is_capability_writable("rinseAidLevel")
            or appliance.get_rinse_aid_level() is not None
        ),
        value_fn=lambda appliance: appliance.get_rinse_aid_level(),
        range_fn=lambda appliance: appliance.get_rinse_aid_level_range(),
        command_payload_fn=lambda value, appliance: (
            appliance.get_set_rinse_aid_level_command(int(round(value)))
        ),
        default_min=0.0,
        default_max=6.0,
        default_step=1.0,
    ),
)

FRIDGE_FREEZER_TEMPERATURE_NUMBERS: tuple[
    ElectroluxSubmoduleTemperatureNumberDescription[CRAppliance], ...
] = (
    ElectroluxSubmoduleTemperatureNumberDescription[CRAppliance](
        key="target_temperature",
        translation_key="target_temperature",
        device_class=NumberDeviceClass.TEMPERATURE,
        exists_fn=lambda appliance, submodule: (
            appliance.is_cavity_feature_supported(submodule, TARGET_TEMPERATURE_C)
            or appliance.is_cavity_feature_supported(submodule, TARGET_TEMPERATURE_F)
        ),
        value_fn=lambda appliance, submodule, temp_unit: (
            appliance.get_current_cavity_target_temperature_c(submodule)
            if temp_unit == UnitOfTemperature.CELSIUS
            else appliance.get_current_cavity_target_temperature_f(submodule)
        ),
        min_fn=lambda appliance, submodule: appliance.get_supported_min_temperature(
            submodule
        ),
        max_fn=lambda appliance, submodule: appliance.get_supported_max_temperature(
            submodule
        ),
        step_fn=lambda appliance, submodule: appliance.get_supported_step_temperature(
            submodule
        ),
        command_payload_fn=lambda value, appliance, submodule, temp_unit: (
            appliance.get_set_cavity_temperature_c_command(submodule, value)
            if temp_unit == UnitOfTemperature.CELSIUS
            else appliance.get_set_cavity_temperature_f_command(submodule, value)
        ),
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

    if isinstance(appliance_data, OVAppliance):
        entities.extend(
            ElectroluxTemperatureNumber(appliance_data, coordinator, description)
            for description in OVEN_TEMPERATURE_NUMBERS
            if description.exists_fn(appliance_data)
        )

    if isinstance(appliance_data, SOAppliance):
        cavities = appliance_data.get_supported_cavities()
        entities.extend(
            ElectroluxSubmoduleTemperatureNumber(
                appliance_data, coordinator, description, cavity
            )
            for cavity in cavities
            for description in STRUCTURED_OVEN_TEMPERATURE_NUMBERS
            if description.exists_fn(appliance_data, cavity)
        )
        entities.extend(
            ElectroluxSubmoduleGenericNumber(
                appliance_data, coordinator, description, cavity
            )
            for cavity in cavities
            for description in STRUCTURED_OVEN_SUBMODULE_NUMBERS
            if description.exists_fn(appliance_data, cavity)
        )
        entities.extend(
            ElectroluxGenericNumber(appliance_data, coordinator, description)
            for description in STRUCTURED_OVEN_ROOT_NUMBERS
            if description.exists_fn(appliance_data)
        )

    if isinstance(appliance_data, TDAppliance):
        entities.extend(
            ElectroluxGenericNumber(appliance_data, coordinator, description)
            for description in TD_NUMBERS
            if description.exists_fn(appliance_data)
        )

    if isinstance(appliance_data, DWAppliance):
        entities.extend(
            ElectroluxGenericNumber(appliance_data, coordinator, description)
            for description in DW_NUMBERS
            if description.exists_fn(appliance_data)
        )

    if isinstance(appliance_data, CRAppliance):
        target_temperature_cavities = [FRIDGE, FREEZER]
        cavities = [
            cavity
            for cavity in appliance_data.get_supported_cavities()
            if cavity in target_temperature_cavities
        ]

        entities.extend(
            ElectroluxSubmoduleTemperatureNumber(
                appliance_data, coordinator, description, cavity
            )
            for cavity in cavities
            for description in FRIDGE_FREEZER_TEMPERATURE_NUMBERS
            if description.exists_fn(appliance_data, cavity)
        )

    return entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ElectroluxConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Number entity for Electrolux Integration."""
    await async_setup_entities_helper(
        hass, entry, async_add_entities, build_entities_for_appliance
    )


class ElectroluxBaseNumber[T: ApplianceData](
    ElectroluxBaseEntity[T], NumberEntity, ABC
):
    """Base class for Electrolux integration number entities."""

    def __init__(
        self,
        appliance_data: T,
        coordinator: ElectroluxDataUpdateCoordinator,
        unique_id_suffix: str,
    ) -> None:
        """Initialize the number box."""
        super().__init__(appliance_data, coordinator, unique_id_suffix)
        # setting default values for min, max and step so the attributes are created by the time _update_attr_state is called
        self._attr_native_min_value = 0.0
        self._attr_native_max_value = 100.0
        self._attr_native_step = 1.0

    @override
    def _update_attr_state(self) -> bool:
        state_updated = False

        new_value = self._get_value()
        if self._attr_native_value != new_value:
            self._attr_native_value = new_value
            state_updated = True

        new_min = self._get_min()
        if self._attr_native_min_value != new_min:
            self._attr_native_min_value = new_min
            state_updated = True

        new_max = self._get_max()
        if self._attr_native_max_value != new_max:
            self._attr_native_max_value = new_max
            state_updated = True

        new_step = self._get_step()
        # Programs with a fixed value report a step of 0, keep the last valid step
        if new_step and self._attr_native_step != new_step:
            self._attr_native_step = new_step
            state_updated = True

        return state_updated

    @abstractmethod
    def _get_value(self) -> float | None:
        raise NotImplementedError

    @abstractmethod
    def _get_min(self) -> float:
        raise NotImplementedError

    @abstractmethod
    def _get_max(self) -> float:
        raise NotImplementedError

    @abstractmethod
    def _get_step(self) -> float:
        raise NotImplementedError

    @abstractmethod
    def _get_command_payload(self, value: float) -> dict[str, Any]:
        raise NotImplementedError

    @override
    async def async_set_native_value(self, value: float) -> None:
        """Set Electrolux number to value."""
        command = self._get_command_payload(value)
        await self.coordinator.send_command(command)


class ElectroluxGenericNumber[T: ApplianceData](ElectroluxBaseNumber[T]):
    """Representation of a generic/duration Electrolux number entity."""

    entity_description: ElectroluxGenericNumberDescription[T]

    def __init__(
        self,
        appliance_data: T,
        coordinator: ElectroluxDataUpdateCoordinator,
        description: ElectroluxGenericNumberDescription[T],
    ) -> None:
        """Initialize the generic number entity."""
        super().__init__(appliance_data, coordinator, description.key)
        self.entity_description = description
        self._attr_native_min_value = description.default_min
        self._attr_native_max_value = description.default_max
        self._attr_native_step = description.default_step

    @property
    @override
    def available(self) -> bool:
        """Return False when offline or capability range is locked (e.g., min == max)."""
        return super().available and self.entity_description.available_fn(
            self._appliance_data
        )

    @override
    def _get_value(self) -> float | None:
        return self.entity_description.value_fn(self._appliance_data)

    @override
    def _get_min(self) -> float:
        bounds = self.entity_description.range_fn(self._appliance_data)
        val = bounds.get(MIN)
        return float(val) if val is not None else self.entity_description.default_min

    @override
    def _get_max(self) -> float:
        bounds = self.entity_description.range_fn(self._appliance_data)
        val = bounds.get(MAX)
        return float(val) if val is not None else self.entity_description.default_max

    @override
    def _get_step(self) -> float:
        bounds = self.entity_description.range_fn(self._appliance_data)
        val = bounds.get(STEP)
        return float(val) if val is not None else self.entity_description.default_step

    @override
    def _get_command_payload(self, value: float) -> dict[str, Any]:
        rounded = round_to_multiple_of_step(value, self._attr_native_step)
        return self.entity_description.command_payload_fn(rounded, self._appliance_data)


class ElectroluxSubmoduleGenericNumber[T: ApplianceData](ElectroluxBaseNumber[T]):
    """Representation of a generic/duration Electrolux submodule number entity."""

    entity_description: ElectroluxSubmoduleGenericNumberDescription[T]

    def __init__(
        self,
        appliance_data: T,
        coordinator: ElectroluxDataUpdateCoordinator,
        description: ElectroluxSubmoduleGenericNumberDescription[T],
        submodule: str,
    ) -> None:
        """Initialize the submodule generic number entity."""
        entity_key = f"{convert_to_snake_case(submodule)}_{description.key}"
        super().__init__(appliance_data, coordinator, entity_key)
        self.entity_description = description
        self._submodule = submodule
        self._attr_translation_key = (
            f"{convert_to_snake_case(submodule)}_{description.translation_key}"
        )
        self._attr_native_min_value = description.default_min
        self._attr_native_max_value = description.default_max
        self._attr_native_step = description.default_step

    @property
    @override
    def available(self) -> bool:
        """Return False when offline or capability range is locked."""
        return super().available and self.entity_description.available_fn(
            self._appliance_data, self._submodule
        )

    @override
    def _get_value(self) -> float | None:
        return self.entity_description.value_fn(self._appliance_data, self._submodule)

    @override
    def _get_min(self) -> float:
        bounds = self.entity_description.range_fn(self._appliance_data, self._submodule)
        val = bounds.get(MIN)
        return float(val) if val is not None else self.entity_description.default_min

    @override
    def _get_max(self) -> float:
        bounds = self.entity_description.range_fn(self._appliance_data, self._submodule)
        val = bounds.get(MAX)
        return float(val) if val is not None else self.entity_description.default_max

    @override
    def _get_step(self) -> float:
        bounds = self.entity_description.range_fn(self._appliance_data, self._submodule)
        val = bounds.get(STEP)
        return float(val) if val is not None else self.entity_description.default_step

    @override
    def _get_command_payload(self, value: float) -> dict[str, Any]:
        rounded = round_to_multiple_of_step(value, self._attr_native_step)
        return self.entity_description.command_payload_fn(
            rounded, self._appliance_data, self._submodule
        )


class ElectroluxTemperatureNumber[T: OVAppliance](ElectroluxBaseNumber[T]):
    """Representation of an Electrolux temperature number."""

    entity_description: ElectroluxTemperatureNumberDescription[T]

    def __init__(
        self,
        appliance_data: T,
        coordinator: ElectroluxDataUpdateCoordinator,
        description: ElectroluxTemperatureNumberDescription[T],
    ) -> None:
        """Initialize the number box."""
        super().__init__(appliance_data, coordinator, description.key)
        self._attr_native_unit_of_measurement = self._get_temperature_unit()
        self.entity_description = description

    @override
    def _update_attr_state(self) -> bool:
        state_updated = super()._update_attr_state()

        new_unit = self._get_temperature_unit()
        if self._attr_native_unit_of_measurement != new_unit:
            self._attr_native_unit_of_measurement = new_unit
            state_updated = True

        return state_updated

    @override
    def _get_min(self) -> float:
        min_value = self.entity_description.min_fn(self._appliance_data)
        return round_to_multiple_of_step(min_value, self._get_step())

    @override
    def _get_max(self) -> float:
        max_value = self.entity_description.max_fn(self._appliance_data)
        return round_to_multiple_of_step(max_value, self._get_step())

    @override
    def _get_step(self) -> float:
        return self.entity_description.step_fn(self._appliance_data)

    @override
    def _get_command_payload(self, value: float) -> dict[str, Any]:
        temp_unit = self._get_temperature_unit()
        rounded_value = round_to_multiple_of_step(
            value,
            self.entity_description.step_fn(self._appliance_data),
        )
        return self.entity_description.command_payload_fn(
            rounded_value, self._appliance_data, temp_unit
        )

    @override
    def _get_value(self) -> float | None:
        temp_unit = self._get_temperature_unit()
        return self.entity_description.value_fn(self._appliance_data, temp_unit)

    def _get_temperature_unit(self) -> UnitOfTemperature:
        temp_unit = self._appliance_data.get_current_temperature_unit()

        if temp_unit is not None:
            temp_unit = temp_unit.upper()

        return ELECTROLUX_TO_HA_TEMPERATURE_UNIT.get(
            temp_unit, UnitOfTemperature.CELSIUS
        )


class ElectroluxSubmoduleTemperatureNumber[T: CRAppliance | SOAppliance](
    ElectroluxBaseNumber[T]
):
    """Representation of an Electrolux temperature number for a submodule."""

    entity_description: ElectroluxSubmoduleTemperatureNumberDescription[T]

    def __init__(
        self,
        appliance_data: T,
        coordinator: ElectroluxDataUpdateCoordinator,
        description: ElectroluxSubmoduleTemperatureNumberDescription[T],
        submodule: str,
    ) -> None:
        """Initialize the number box."""
        entity_key = f"{convert_to_snake_case(submodule)}_{description.key}"
        super().__init__(appliance_data, coordinator, entity_key)
        self._attr_native_unit_of_measurement = self._get_temperature_unit()
        self.entity_description = description
        self._submodule = submodule
        self._attr_translation_key = (
            f"{convert_to_snake_case(submodule)}_{description.translation_key}"
        )

    @override
    def _update_attr_state(self) -> bool:
        state_updated = super()._update_attr_state()

        new_unit = self._get_temperature_unit()
        if self._attr_native_unit_of_measurement != new_unit:
            self._attr_native_unit_of_measurement = new_unit
            state_updated = True

        return state_updated

    @override
    def _get_min(self) -> float:
        min_value = self.entity_description.min_fn(
            self._appliance_data, self._submodule
        )
        return round_to_multiple_of_step(min_value, self._get_step())

    @override
    def _get_max(self) -> float:
        max_value = self.entity_description.max_fn(
            self._appliance_data, self._submodule
        )
        return round_to_multiple_of_step(max_value, self._get_step())

    @override
    def _get_step(self) -> float:
        return self.entity_description.step_fn(self._appliance_data, self._submodule)

    @override
    def _get_command_payload(self, value: float) -> dict[str, Any]:
        temp_unit = self._get_temperature_unit()
        rounded_value = round_to_multiple_of_step(
            value,
            self.entity_description.step_fn(self._appliance_data, self._submodule),
        )
        return self.entity_description.command_payload_fn(
            rounded_value, self._appliance_data, self._submodule, temp_unit
        )

    @override
    def _get_value(self) -> float | None:
        temp_unit = self._get_temperature_unit()
        return self.entity_description.value_fn(
            self._appliance_data, self._submodule, temp_unit
        )

    def _get_temperature_unit(self) -> UnitOfTemperature:
        temp_unit = self._appliance_data.get_current_temperature_unit()

        if temp_unit is not None:
            temp_unit = temp_unit.upper()

        return ELECTROLUX_TO_HA_TEMPERATURE_UNIT.get(
            temp_unit, UnitOfTemperature.CELSIUS
        )
