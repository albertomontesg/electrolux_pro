"""Electrolux coordinator class."""

from asyncio import Task
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
import logging
from typing import Any, override

from electrolux_group_developer_sdk.client.appliance_client import (
    ApplianceClient,
    apply_sse_update,
)
from electrolux_group_developer_sdk.client.appliances.appliance_data import (
    ApplianceData,
)
from electrolux_group_developer_sdk.client.client_exception import (
    ApplianceClientException,
)
from electrolux_group_developer_sdk.client.dto.appliance_state import ApplianceState

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .cloud_device import ElectroluxCloudStatus
from .const import DOMAIN

_LOGGER: logging.Logger = logging.getLogger(__name__)


@dataclass(kw_only=True, slots=True)
class ElectroluxData:
    """Electrolux data type."""

    client: ApplianceClient
    appliances: list[ApplianceData]
    coordinators: dict[str, ElectroluxDataUpdateCoordinator]
    sse_task: Task[Any]
    on_livestream_opening_callback_list: list[Callable[[], Awaitable[None]]]
    cloud_status: ElectroluxCloudStatus
    hub_device_id: str


type ElectroluxConfigEntry = ConfigEntry[ElectroluxData]


class ElectroluxDataUpdateCoordinator(DataUpdateCoordinator[ApplianceState]):
    """Class for fetching appliance data from the API."""

    config_entry: ElectroluxConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ElectroluxConfigEntry,
        client: ApplianceClient,
        appliance_id: str,
        *,
        initial_state: ApplianceState | None = None,
    ) -> None:
        """Initialize."""
        self.client = client
        self._appliance_id = appliance_id
        self._appliance_available: bool | None = None
        self._initial_state = initial_state
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=f"{DOMAIN}_{config_entry.entry_id}_{appliance_id}",
            update_interval=None,
            always_update=False,
        )

    @property
    def appliance_connected(self) -> bool:
        """Return True if the appliance reports connected to the cloud."""
        data: ApplianceState | None = self.data
        if data is None:
            return False
        return (data.connectionState or "").lower() == "connected"

    def _log_connectivity_transition(self, state: ApplianceState) -> None:
        """Log once when an appliance transitions offline or back online."""
        is_connected = (state.connectionState or "").lower() == "connected"
        if self._appliance_available is None:
            self._appliance_available = is_connected
            if not is_connected:
                _LOGGER.warning(
                    "Appliance %s is unavailable (disconnected)", self._appliance_id
                )
        elif self._appliance_available and not is_connected:
            self._appliance_available = False
            _LOGGER.warning(
                "Appliance %s is unavailable (disconnected)", self._appliance_id
            )
        elif not self._appliance_available and is_connected:
            self._appliance_available = True
            _LOGGER.info("Appliance %s is back online", self._appliance_id)

    @override
    async def _async_update_data(self) -> ApplianceState:
        """Return the current appliance state (SSE keeps it updated)."""
        if self._initial_state is not None:
            appliance_state = self._initial_state
            self._initial_state = None
            self._log_connectivity_transition(appliance_state)
            return appliance_state

        try:
            appliance_state = await self.client.get_appliance_state(self._appliance_id)
        except ValueError as exception:
            raise UpdateFailed(exception) from exception
        except ApplianceClientException as exception:
            if hasattr(self.config_entry, "runtime_data") and self.config_entry.runtime_data is not None:
                self.config_entry.runtime_data.cloud_status.set_api_connected(False)
            raise UpdateFailed(exception) from exception
        else:
            if hasattr(self.config_entry, "runtime_data") and self.config_entry.runtime_data is not None:
                self.config_entry.runtime_data.cloud_status.set_api_connected(True)
            self._log_connectivity_transition(appliance_state)
            return appliance_state

    def add_client_listener(self) -> None:
        """Register an SSE listener to the appliance client for appliance state updates."""
        self.client.add_listener(self._appliance_id, self.callback_handle_event)

    def remove_client_listeners(self) -> None:
        """Remove all SSE listeners."""
        self.client.remove_all_listeners_by_appliance_id(self._appliance_id)

    def callback_handle_event(self, event: dict[str, Any]) -> None:
        """Handle an incoming SSE event. Event will look like: {"userId": "...", "applianceId": "...", "property": "timeToEnd", "value": 720}."""
        current_state: ApplianceState | None = self.data
        if current_state is None:
            return

        updated_state = apply_sse_update(
            current_state,
            event,
        )

        self._log_connectivity_transition(updated_state)
        self.async_set_updated_data(updated_state)

    async def send_command(
        self, command: dict[str, Any], *, refresh: bool = True
    ) -> None:
        """Send a command to the appliance, optionally refreshing the coordinator afterwards."""
        try:
            await self.client.send_command(self._appliance_id, command)
        except ApplianceClientException as exception:
            if exception.status in [401, 403]:
                self.config_entry.async_start_reauth(self.hass)
                raise ConfigEntryAuthFailed(
                    translation_domain=DOMAIN,
                    translation_key="authorization_failed",
                ) from exception
            if exception.status == 406:
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key="command_validation_failed",
                ) from exception

            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="generic_error",
            ) from exception
        else:
            if refresh:
                await self.async_refresh()

    def add_livestream_opening_callback(
        self, callback: Callable[[], Awaitable[None]]
    ) -> None:
        """Add a callback to be called when the livestream opens."""
        self.config_entry.runtime_data.on_livestream_opening_callback_list.append(
            callback
        )

    def remove_livestream_opening_callback(
        self, callback: Callable[[], Awaitable[None]]
    ) -> None:
        """Remove a callback that was previously added to be called when the livestream opens."""
        self.config_entry.runtime_data.on_livestream_opening_callback_list.remove(
            callback
        )
