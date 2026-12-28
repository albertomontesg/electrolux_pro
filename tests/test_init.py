"""Unit test for Electrolux init flow."""

from datetime import timedelta
from unittest.mock import AsyncMock, patch

from electrolux_group_developer_sdk.client.appliance_data_factory import (
    appliance_data_factory,
)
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
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)
from syrupy.assertion import SnapshotAssertion

from custom_components.electrolux_pro import (
    ElectroluxData,
    async_remove_config_entry_device,
)
from custom_components.electrolux_pro.const import DOMAIN
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from . import (
    APPLIANCE_FIXTURES,
    get_fixture_name,
    load_appliance,
    load_appliance_details,
    load_appliance_state,
    setup_integration,
)


async def test_async_setup_entry_success(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    appliances: AsyncMock,
    mock_token_manager: AsyncMock,
) -> None:
    """Test successful setup of the Electrolux integration."""
    await setup_integration(hass, mock_config_entry)

    # Check integration is loaded
    assert mock_config_entry.state is ConfigEntryState.LOADED
    assert mock_config_entry.runtime_data is not None
    assert isinstance(mock_config_entry.runtime_data, ElectroluxData)

    # Unload the config entry
    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.NOT_LOADED


def test_appliance_fixture_data() -> None:
    """Test that all appliance fixtures are configured correctly."""
    appliance_id_set = set()
    for appliance_fixture in APPLIANCE_FIXTURES:
        appliance = load_appliance(appliance_fixture)
        appliance_id = appliance.applianceId
        assert appliance_id not in appliance_id_set, (
            f"Duplicate appliance ID {appliance_id} detected in fixture {appliance_fixture}"
        )

        appliance_state = load_appliance_state(appliance_fixture)
        assert appliance_id == appliance_state.applianceId, (
            f"Appliance ID in state {appliance_state.applianceId} does not match appliance ID in appliance object {appliance_id}"
        )

        appliance_id_set.add(appliance_id)


async def test_all_appliances(
    hass: HomeAssistant,
    snapshot: SnapshotAssertion,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
) -> None:
    """Test all entities for all appliance fixtures."""
    await setup_integration(hass, mock_config_entry)

    appliance_list: list[ApplianceData] = await appliances.get_appliance_data()
    for appliance in appliance_list:
        appliance_id = appliance.appliance.applianceId

        device = device_registry.async_get_device_by_identifier(
            (DOMAIN, appliance_id), mock_config_entry.entry_id
        )

        assert device is not None
        assert device == snapshot(name=get_fixture_name(appliance_id))


async def test_check_for_dynamic_devices(
    hass: HomeAssistant,
    mock_appliance_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
) -> None:
    """Test that the integration adds and removes devices correctly."""
    old_appliance_fixture = "fenix_oven"
    old_appliance_id = "900412569_00:43319382-443E0748CCD4"

    new_appliance_fixture = "pux_oven"
    new_appliance_id = "949288049_00:11112225-443E076A37D6"

    def set_appliance_fixture_mock(appliance_fixture: str):

        appliance = load_appliance(appliance_fixture)
        details = load_appliance_details(appliance_fixture)
        state = load_appliance_state(appliance_fixture)

        appliance_data = appliance_data_factory(
            appliance=appliance,
            details=details,
            state=state,
        )

        mock_appliance_client.get_appliance_data.return_value = [appliance_data]

    set_appliance_fixture_mock(old_appliance_fixture)

    await setup_integration(hass, mock_config_entry)

    assert (
        device_registry.async_get_device_by_identifier(
            (DOMAIN, old_appliance_id), mock_config_entry.entry_id
        )
        is not None
    )
    assert (
        device_registry.async_get_device_by_identifier(
            (DOMAIN, new_appliance_id), mock_config_entry.entry_id
        )
        is None
    )

    set_appliance_fixture_mock(new_appliance_fixture)

    event_stream_call_args = mock_appliance_client.start_event_stream.call_args.args
    assert event_stream_call_args is not None
    assert len(event_stream_call_args) > 0, (
        "start_event_stream method called without any callbacks specified"
    )

    callback_list = event_stream_call_args[0]
    for callback in callback_list:
        await callback()

    assert (
        device_registry.async_get_device_by_identifier(
            (DOMAIN, old_appliance_id), mock_config_entry.entry_id
        )
        is None
    )
    assert (
        device_registry.async_get_device_by_identifier(
            (DOMAIN, new_appliance_id), mock_config_entry.entry_id
        )
        is not None
    )


@pytest.mark.parametrize(
    ("exception", "entry_state"),
    [
        (ApplianceClientException(), ConfigEntryState.SETUP_RETRY),
    ],
)
async def test_appliance_client_exception(
    hass: HomeAssistant,
    mock_appliance_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
    exception: Exception,
    entry_state: ConfigEntryState,
) -> None:
    """Test for handling errors that occur while getting the data of all appliances."""
    mock_appliance_client.get_appliance_data.side_effect = exception

    await setup_integration(hass, mock_config_entry)

    assert mock_config_entry.state is entry_state


async def test_appliance_client_test_connection_failed(
    hass: HomeAssistant,
    mock_appliance_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test a failed connection while testing the connection retries setup."""
    mock_appliance_client.test_connection.side_effect = FailedConnectionException()

    await setup_integration(hass, mock_config_entry)

    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_appliance_client_test_connection_bad_credentials(
    hass: HomeAssistant,
    mock_appliance_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test bad credentials while testing the connection start reauthentication."""
    mock_appliance_client.test_connection.side_effect = BadCredentialsException()

    await setup_integration(hass, mock_config_entry)

    assert mock_config_entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert len(flows) == 1
    assert flows[0]["context"]["source"] == SOURCE_REAUTH
    assert flows[0]["context"]["entry_id"] == mock_config_entry.entry_id


async def test_incomplete_appliance_not_removed(
    hass: HomeAssistant,
    mock_appliance_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
) -> None:
    """Test an appliance still listed without state is not removed on reconnect."""
    appliance_fixture = "fenix_oven"
    appliance_id = "900412569_00:43319382-443E0748CCD4"

    def appliance_data(*, with_state: bool) -> ApplianceData:
        return appliance_data_factory(
            appliance=load_appliance(appliance_fixture),
            details=load_appliance_details(appliance_fixture),
            state=load_appliance_state(appliance_fixture) if with_state else None,
        )

    mock_appliance_client.get_appliance_data.return_value = [
        appliance_data(with_state=True)
    ]
    await setup_integration(hass, mock_config_entry)

    assert device_registry.async_get_device_by_identifier(
        (DOMAIN, appliance_id), mock_config_entry.entry_id
    )

    # The account still lists the appliance, but without its state
    mock_appliance_client.get_appliance_data.return_value = [
        appliance_data(with_state=False)
    ]

    callback_list = mock_appliance_client.start_event_stream.call_args.args[0]
    for callback in callback_list:
        await callback()

    assert device_registry.async_get_device_by_identifier(
        (DOMAIN, appliance_id), mock_config_entry.entry_id
    )
    assert appliance_id in mock_config_entry.runtime_data.coordinators


@pytest.mark.parametrize("appliance_fixture", ["fenix_oven"])
async def test_startup_reuses_initial_state_without_redundant_fetch(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test startup reuses initial snapshot from get_appliance_data without calling get_appliance_state."""
    await setup_integration(hass, mock_config_entry)
    assert mock_config_entry.state is ConfigEntryState.LOADED
    appliances.get_appliance_state.assert_not_called()


@pytest.mark.parametrize("appliance_fixture", ["fenix_oven"])
async def test_remove_config_entry_device(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
) -> None:
    """Test async_remove_config_entry_device protects hub & active devices, allows stale removal."""
    await setup_integration(hass, mock_config_entry)

    hub_device = device_registry.async_get_device_by_identifier(
        (DOMAIN, mock_config_entry.entry_id), mock_config_entry.entry_id
    )
    assert hub_device is not None
    assert await async_remove_config_entry_device(hass, mock_config_entry, hub_device) is False

    active_id = "900412569_00:43319382-443E0748CCD4"
    active_device = device_registry.async_get_device_by_identifier(
        (DOMAIN, active_id), mock_config_entry.entry_id
    )
    assert active_device is not None
    assert await async_remove_config_entry_device(hass, mock_config_entry, active_device) is False

    stale_device = device_registry.async_get_or_create(
        config_entry_id=mock_config_entry.entry_id,
        identifiers={(DOMAIN, "stale_removed_appliance_id")},
        name="Stale Appliance",
    )
    assert await async_remove_config_entry_device(hass, mock_config_entry, stale_device) is True


async def test_periodic_device_reconciliation(
    hass: HomeAssistant,
    mock_appliance_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
) -> None:
    """Test periodic reconciliation adds/removes devices even while SSE stays open."""
    old_fixture = "fenix_oven"
    old_id = "900412569_00:43319382-443E0748CCD4"
    new_fixture = "pux_oven"
    new_id = "949288049_00:11112225-443E076A37D6"

    def _make_data(name: str) -> ApplianceData:
        return appliance_data_factory(
            appliance=load_appliance(name),
            details=load_appliance_details(name),
            state=load_appliance_state(name),
        )

    mock_appliance_client.get_appliance_data.return_value = [_make_data(old_fixture)]
    await setup_integration(hass, mock_config_entry)
    assert device_registry.async_get_device_by_identifier(
        (DOMAIN, old_id), mock_config_entry.entry_id
    )

    mock_appliance_client.get_appliance_data.return_value = [_make_data(new_fixture)]
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=31))
    await hass.async_block_till_done()

    assert (
        device_registry.async_get_device_by_identifier(
            (DOMAIN, old_id), mock_config_entry.entry_id
        )
        is None
    )
    assert (
        device_registry.async_get_device_by_identifier(
            (DOMAIN, new_id), mock_config_entry.entry_id
        )
        is not None
    )


async def test_setup_rolls_back_listeners_on_partial_failure(
    hass: HomeAssistant,
    mock_appliance_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test already-added SSE listeners are rolled back if setup fails mid-loop."""
    app1 = appliance_data_factory(
        appliance=load_appliance("fenix_oven"),
        details=load_appliance_details("fenix_oven"),
        state=load_appliance_state("fenix_oven"),
    )
    app2 = appliance_data_factory(
        appliance=load_appliance("pux_oven"),
        details=load_appliance_details("pux_oven"),
        state=load_appliance_state("pux_oven"),
    )
    mock_appliance_client.get_appliance_data.return_value = [app1, app2]

    call_count = 0

    def _fail_second_listener(appliance_id: str, callback: object) -> None:
        nonlocal call_count
        call_count += 1
        if call_count == 2:
            raise RuntimeError("boom")

    mock_appliance_client.add_listener.side_effect = _fail_second_listener

    await setup_integration(hass, mock_config_entry)
    assert mock_config_entry.state is ConfigEntryState.SETUP_ERROR
    mock_appliance_client.remove_all_listeners_by_appliance_id.assert_called_once_with(
        app1.appliance.applianceId
    )


@pytest.mark.parametrize("appliance_fixture", ["supex_structured_oven"])
async def test_setup_injects_ha_websession(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test setup injects HA's shared aiohttp ClientSession into SDK classes."""
    expected_session = async_get_clientsession(hass)
    with (
        patch(
            "custom_components.electrolux_pro.ApplianceClient",
            return_value=appliances,
        ) as client_cls,
        patch("custom_components.electrolux_pro.TokenManager") as tm_cls,
    ):
        await setup_integration(hass, mock_config_entry)

    assert tm_cls.call_args.kwargs["session"] is expected_session
    assert client_cls.call_args.kwargs["session"] is expected_session


@pytest.mark.parametrize("appliance_fixture", ["fenix_oven"])
async def test_coordinator_refresh_failure_and_recovery(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test coordinator updates cloud_status on refresh errors and recovers cleanly."""
    await setup_integration(hass, mock_config_entry)
    appliance_id = "900412569_00:43319382-443E0748CCD4"
    coordinator = mock_config_entry.runtime_data.coordinators[appliance_id]

    appliances.get_appliance_state.side_effect = ApplianceClientException(status=503)
    await coordinator.async_refresh()
    assert coordinator.last_update_success is False
    assert mock_config_entry.runtime_data.cloud_status.api_connected is False

    appliances.get_appliance_state.side_effect = ValueError("bad payload")
    await coordinator.async_refresh()
    assert coordinator.last_update_success is False

    appliances.get_appliance_state.side_effect = None
    appliances.get_appliance_state.return_value = load_appliance_state("fenix_oven")
    await coordinator.async_refresh()
    assert coordinator.last_update_success is True
    assert mock_config_entry.runtime_data.cloud_status.api_connected is True
