"""
Dedicated Electrolux Cloud service hub device and connectivity sensors.

Isolated in its own module so core appliance platforms remain cleanly
upstream-mergeable to Home Assistant Core.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, override

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.components.binary_sensor.const import BinarySensorDeviceClass
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo

from .const import DOMAIN

if TYPE_CHECKING:
    from .coordinator import ElectroluxConfigEntry


@dataclass
class ElectroluxCloudStatus:
    """Track live Electrolux Cloud API and SSE stream health."""

    api_connected: bool = True
    sse_connected: bool = False
    _listeners: set[Callable[[], None]] = field(default_factory=set, repr=False)

    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Register a callback invoked on connectivity changes."""
        self._listeners.add(listener)

        def _remove() -> None:
            self._listeners.discard(listener)

        return _remove

    def _notify(self) -> None:
        for listener in list(self._listeners):
            listener()

    def set_api_connected(self, connected: bool) -> None:
        """Update REST API reachability and notify listeners if changed."""
        if self.api_connected != connected:
            self.api_connected = connected
            self._notify()

    def set_sse_connected(self, connected: bool) -> None:
        """Update SSE live stream status and notify listeners if changed."""
        if self.sse_connected != connected:
            self.sse_connected = connected
            self._notify()


@dataclass(frozen=True, kw_only=True)
class ElectroluxCloudBinarySensorDescription(BinarySensorEntityDescription):
    """Describe an Electrolux Cloud hub diagnostic binary sensor."""

    value_fn: Callable[[ElectroluxCloudStatus], bool]


CLOUD_BINARY_SENSORS: tuple[ElectroluxCloudBinarySensorDescription, ...] = (
    ElectroluxCloudBinarySensorDescription(
        key="api",
        translation_key="cloud_api",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda status: status.api_connected,
    ),
    ElectroluxCloudBinarySensorDescription(
        key="sse_stream",
        translation_key="sse_stream",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda status: status.sse_connected,
    ),
)


def build_cloud_device_info(entry_id: str) -> DeviceInfo:
    """Build DeviceInfo for the Electrolux Cloud service hub."""
    return DeviceInfo(
        identifiers={(DOMAIN, entry_id)},
        name="Electrolux Cloud",
        manufacturer="Electrolux",
        model="Developer Cloud API",
        entry_type=DeviceEntryType.SERVICE,
        configuration_url="https://developer.electrolux.one",
    )


def register_cloud_hub_device(
    hass: HomeAssistant, entry: ElectroluxConfigEntry
) -> dr.DeviceEntry:
    """Register the Electrolux Cloud service hub device before platform setup."""
    device_registry = dr.async_get(hass)
    return device_registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.entry_id)},
        name="Electrolux Cloud",
        manufacturer="Electrolux",
        model="Developer Cloud API",
        entry_type=DeviceEntryType.SERVICE,
        configuration_url="https://developer.electrolux.one",
    )


class ElectroluxCloudBinarySensor(BinarySensorEntity):
    """Diagnostic connectivity sensor for the Electrolux Cloud service hub."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    entity_description: ElectroluxCloudBinarySensorDescription

    def __init__(
        self,
        entry_id: str,
        unique_id_prefix: str,
        cloud_status: ElectroluxCloudStatus,
        description: ElectroluxCloudBinarySensorDescription,
    ) -> None:
        """Initialize the cloud diagnostic binary sensor."""
        self.entity_description = description
        self._cloud_status = cloud_status
        self._attr_unique_id = f"{unique_id_prefix}_cloud_{description.key}"
        self._attr_device_info = build_cloud_device_info(entry_id)

    @property
    @override
    def is_on(self) -> bool:
        """Return current cloud connectivity status."""
        return self.entity_description.value_fn(self._cloud_status)

    @override
    async def async_added_to_hass(self) -> None:
        """Subscribe to cloud status updates when added to HA."""
        await super().async_added_to_hass()
        self.async_on_remove(
            self._cloud_status.add_listener(self._handle_status_update)
        )

    @callback
    def _handle_status_update(self) -> None:
        """Push updated cloud connectivity state to HA."""
        self.async_write_ha_state()


def build_cloud_entities(
    entry: ElectroluxConfigEntry,
) -> list[ElectroluxCloudBinarySensor]:
    """Create the diagnostic binary sensors for the Electrolux Cloud hub."""
    cloud_status = entry.runtime_data.cloud_status
    unique_id_prefix = entry.unique_id or entry.entry_id
    return [
        ElectroluxCloudBinarySensor(
            entry.entry_id, unique_id_prefix, cloud_status, description
        )
        for description in CLOUD_BINARY_SENSORS
    ]
