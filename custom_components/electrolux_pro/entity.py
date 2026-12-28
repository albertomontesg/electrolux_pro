"""Base entity for Electrolux integration."""

from abc import abstractmethod
import logging
from typing import TYPE_CHECKING, override

from electrolux_group_developer_sdk.client.appliances.appliance_data import (
    ApplianceData,
)
from electrolux_group_developer_sdk.client.dto.appliance_state import ApplianceState

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ElectroluxDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)


class ElectroluxBaseEntity[T: ApplianceData](
    CoordinatorEntity[ElectroluxDataUpdateCoordinator]
):
    """Base class for Electrolux entities."""

    _attr_has_entity_name = True

    def __init__(
        self,
        appliance_data: T,
        coordinator: ElectroluxDataUpdateCoordinator,
        unique_id_suffix: str,
    ) -> None:
        """Initialize the base device."""
        super().__init__(coordinator)
        appliance_name = appliance_data.appliance.applianceName
        appliance_id = appliance_data.appliance.applianceId

        if TYPE_CHECKING:
            assert appliance_data.details
            assert appliance_data.state

        appliance_info = appliance_data.details.applianceInfo

        self._appliance_data = appliance_data
        self._attr_unique_id = f"{appliance_id}_{unique_id_suffix}"
        self._appliance_id = appliance_id
        self._appliance_capabilities = appliance_data.details.capabilities
        self._last_available: bool | None = None

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, appliance_id)},
            via_device_id=coordinator.config_entry.runtime_data.hub_device_id,
            name=appliance_name,
            manufacturer=appliance_info.brand,
            model=appliance_info.model,
            model_id=appliance_data.model_id,
            serial_number=appliance_data.serial_number or appliance_info.serialNumber,
            sw_version=appliance_data.sw_version,
            hw_version=appliance_data.hw_version,
        )

    @property
    @override
    def available(self) -> bool:
        """Return True if coordinator and appliance are available."""
        return super().available and self.coordinator.appliance_connected

    @override
    async def async_added_to_hass(self) -> None:
        """When entity is added to HA."""
        await super().async_added_to_hass()
        self._handle_coordinator_update()

    @abstractmethod
    def _update_attr_state(self) -> bool:
        """Update entity-specific attributes. Returns True if any attributes were changed, otherwise False."""

    @callback
    @override
    def _handle_coordinator_update(self) -> None:
        """When the coordinator updates."""
        appliance_state: ApplianceState | None = self.coordinator.data
        if appliance_state is None:
            _LOGGER.warning("Appliance %s not found in update", self._appliance_id)
            return

        # Update state
        self._appliance_data.update_state(appliance_state)
        state_changed = self._update_attr_state()
        current_available = self.available
        availability_changed = self._last_available != current_available
        self._last_available = current_available

        if state_changed or availability_changed:
            self.async_write_ha_state()
