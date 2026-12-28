"""The Electrolux integration."""

import asyncio
from asyncio import CancelledError
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
import logging

from electrolux_group_developer_sdk.auth.token_manager import TokenManager
from electrolux_group_developer_sdk.client.appliance_client import ApplianceClient
from electrolux_group_developer_sdk.client.appliances.appliance_data import (
    ApplianceData,
)
from electrolux_group_developer_sdk.client.bad_credentials_exception import (
    BadCredentialsException,
)
from electrolux_group_developer_sdk.client.client_exception import (
    ApplianceClientException,
)
from electrolux_group_developer_sdk.client.failed_connection_exception import (
    FailedConnectionException,
)

from homeassistant.const import CONF_ACCESS_TOKEN, CONF_API_KEY, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv, device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_interval

from .cloud_device import ElectroluxCloudStatus, register_cloud_hub_device
from .const import CONF_REFRESH_TOKEN, DOMAIN, NEW_APPLIANCE_SIGNAL, USER_AGENT
from .coordinator import (
    ElectroluxConfigEntry,
    ElectroluxData,
    ElectroluxDataUpdateCoordinator,
)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

_LOGGER: logging.Logger = logging.getLogger(__name__)

STARTUP_CONCURRENCY_LIMIT = 4
DEVICE_RECONCILE_INTERVAL = timedelta(minutes=30)

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.CLIMATE,
    Platform.FAN,
    Platform.HUMIDIFIER,
    Platform.LIGHT,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.VACUUM,
]


async def async_setup_entry(hass: HomeAssistant, entry: ElectroluxConfigEntry) -> bool:
    """Set up Electrolux integration entry."""

    session = async_get_clientsession(hass)
    token_manager = create_token_manager(hass, entry)
    client = ApplianceClient(
        token_manager=token_manager,
        external_user_agent=USER_AGENT,
        session=session,
    )

    try:
        await client.test_connection()
    except BadCredentialsException as e:
        raise ConfigEntryAuthFailed(
            translation_domain=DOMAIN,
            translation_key="bad_credentials",
        ) from e
    except FailedConnectionException as e:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="connection_failed",
        ) from e

    try:
        appliances = await fetch_appliance_data(client)
    except ApplianceClientException as e:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="fetch_appliances_failed",
        ) from e

    coordinators: dict[str, ElectroluxDataUpdateCoordinator] = {}
    cloud_status = ElectroluxCloudStatus(api_connected=True, sse_connected=False)
    on_livestream_opening_callback_list: list[Callable[[], Awaitable[None]]] = []
    reconcile_lock = asyncio.Lock()

    async def on_livestream_opened_callback() -> None:
        """Mark SSE stream connected and check for new/removed devices."""
        cloud_status.set_sse_connected(True)
        async with reconcile_lock:
            await _check_for_new_devices(hass, entry, client)

    on_livestream_opening_callback_list.append(on_livestream_opened_callback)

    semaphore = asyncio.Semaphore(STARTUP_CONCURRENCY_LIMIT)

    async def _init_coordinator(
        appliance: ApplianceData,
    ) -> tuple[str, ElectroluxDataUpdateCoordinator]:
        appliance_id = appliance.appliance.applianceId
        coordinator = ElectroluxDataUpdateCoordinator(
            hass,
            entry,
            client=client,
            appliance_id=appliance_id,
            initial_state=appliance.state,
        )
        async with semaphore:
            await coordinator.async_config_entry_first_refresh()
        return appliance_id, coordinator

    registered_coordinators: list[ElectroluxDataUpdateCoordinator] = []
    try:
        initialized = await asyncio.gather(
            *(_init_coordinator(appliance) for appliance in appliances)
        )
        for appliance_id, coordinator in initialized:
            coordinator.add_client_listener()
            registered_coordinators.append(coordinator)
            coordinators[appliance_id] = coordinator
            # Device state is refreshed whenever the SSE connection opens.
            on_livestream_opening_callback_list.append(coordinator.async_refresh)
    except Exception:
        for coordinator in registered_coordinators:
            coordinator.remove_client_listeners()
        raise

    async def _run_event_stream() -> None:
        """Run the SSE event stream and mark disconnected when it terminates."""
        try:
            await client.start_event_stream(on_livestream_opening_callback_list)
        finally:
            cloud_status.set_sse_connected(False)

    sse_task = entry.async_create_background_task(
        hass,
        _run_event_stream(),
        "electrolux event listener",
    )

    hub_device = register_cloud_hub_device(hass, entry)

    entry.runtime_data = ElectroluxData(
        client=client,
        appliances=appliances,
        coordinators=coordinators,
        sse_task=sse_task,
        on_livestream_opening_callback_list=on_livestream_opening_callback_list,
        cloud_status=cloud_status,
        hub_device_id=hub_device.id,
    )

    async def _periodic_device_reconcile(_now: datetime) -> None:
        """Periodically reconcile added/removed appliances even if SSE stays open."""
        async with reconcile_lock:
            try:
                await _check_for_new_devices(hass, entry, client)
            except ApplianceClientException as err:
                _LOGGER.debug("Periodic device reconciliation failed: %s", err)

    entry.async_on_unload(
        async_track_time_interval(
            hass,
            _periodic_device_reconcile,
            DEVICE_RECONCILE_INTERVAL,
            cancel_on_shutdown=True,
        )
    )

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def async_remove_config_entry_device(
    hass: HomeAssistant,
    config_entry: ElectroluxConfigEntry,
    device_entry: dr.DeviceEntry,
) -> bool:
    """Allow manual removal of stale appliance devices that are no longer active."""
    active_ids = set(config_entry.runtime_data.coordinators.keys())
    for domain, identifier in device_entry.identifiers:
        if domain != DOMAIN:
            continue
        if identifier == config_entry.entry_id or identifier in active_ids:
            return False
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ElectroluxConfigEntry) -> bool:
    """Unload a config entry."""
    # Remove SSE listeners
    coordinators = entry.runtime_data.coordinators
    for coordinator in coordinators.values():
        coordinator.remove_client_listeners()

    # Cancel SSE task
    sse_task = entry.runtime_data.sse_task
    sse_task.cancel()
    try:
        await sse_task
    except CancelledError:
        _LOGGER.info("SSE stream cancelled for entry %s", entry.entry_id)

    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


def create_token_manager(
    hass: HomeAssistant,
    entry: ElectroluxConfigEntry,
) -> TokenManager:
    """Create a token manager for the Electrolux integration."""

    def save_tokens(new_access: str, new_refresh: str, new_api_key: str) -> None:
        hass.config_entries.async_update_entry(
            entry,
            data={
                **entry.data,
                CONF_API_KEY: new_api_key,
                CONF_ACCESS_TOKEN: new_access,
                CONF_REFRESH_TOKEN: new_refresh,
            },
        )

    return TokenManager(
        entry.data[CONF_ACCESS_TOKEN],
        entry.data[CONF_REFRESH_TOKEN],
        entry.data[CONF_API_KEY],
        save_tokens,
        session=async_get_clientsession(hass),
    )


async def _check_for_new_devices(
    hass: HomeAssistant,
    entry: ElectroluxConfigEntry,
    client: ApplianceClient,
) -> None:
    """Fetch appliances from API and trigger discovery for any new ones."""
    _LOGGER.info("Checking for new devices")

    coordinators = entry.runtime_data.coordinators
    on_livestream_opening_callback_list = (
        entry.runtime_data.on_livestream_opening_callback_list
    )
    all_appliances = await client.get_appliance_data()
    appliances = _filter_complete_appliances(all_appliances)
    entry.runtime_data.appliances = appliances

    existing_ids = set(coordinators.keys())

    for appliance in appliances:
        appliance_id = appliance.appliance.applianceId
        # Detect NEW appliances
        if appliance_id not in existing_ids:
            # Create coordinator for appliance
            coordinator = ElectroluxDataUpdateCoordinator(
                hass, entry, client=client, appliance_id=appliance_id
            )

            await coordinator.async_refresh()

            coordinator.add_client_listener()
            coordinators[appliance_id] = coordinator
            on_livestream_opening_callback_list.append(coordinator.async_refresh)

            # Notify all platforms
            async_dispatcher_send(
                hass, f"{NEW_APPLIANCE_SIGNAL}_{entry.entry_id}", appliance
            )

    # Detect MISSING appliances
    # Use the unfiltered list, so an appliance that is still listed but returned
    # without details or state is not removed.
    discovered_ids = {appliance.appliance.applianceId for appliance in all_appliances}
    missing_ids = existing_ids - discovered_ids
    device_registry = dr.async_get(hass)
    for missing_id in missing_ids:
        _LOGGER.warning("Appliance %s no longer found, removing", missing_id)

        # Remove coordinator
        coordinator = coordinators.pop(missing_id)
        coordinator.remove_client_listeners()
        on_livestream_opening_callback_list.remove(coordinator.async_refresh)

        device_entry = device_registry.async_get_device_by_identifier(
            (DOMAIN, missing_id), entry.entry_id
        )

        if device_entry:
            device_registry.async_remove_device(device_entry.id)


async def fetch_appliance_data(client: ApplianceClient) -> list[ApplianceData]:
    """Helper method to retrieve all the appliances data from the Electrolux APIs."""
    try:
        appliances = await client.get_appliance_data()
    except ApplianceClientException as e:
        _LOGGER.warning("Failed to get appliances: %s", e)
        raise

    return _filter_complete_appliances(appliances)


def _filter_complete_appliances(
    appliances: list[ApplianceData],
) -> list[ApplianceData]:
    """Filter out appliances where details or state is None."""
    return [
        appliance
        for appliance in appliances
        if appliance.details is not None and appliance.state is not None
    ]
