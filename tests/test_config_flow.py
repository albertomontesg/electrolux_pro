"""Unit test for Electrolux config flow."""

from collections.abc import Callable
from unittest.mock import AsyncMock, patch

from electrolux_group_developer_sdk.auth.invalid_credentials_exception import (
    InvalidCredentialsException,
)
from electrolux_group_developer_sdk.client.bad_credentials_exception import (
    BadCredentialsException,
)
from electrolux_group_developer_sdk.client.failed_connection_exception import (
    FailedConnectionException,
)
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.electrolux_pro.const import CONF_REFRESH_TOKEN, DOMAIN
from homeassistant import config_entries, data_entry_flow
from homeassistant.const import CONF_ACCESS_TOKEN, CONF_API_KEY
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

valid_user_input = {
    CONF_API_KEY: "test_api_key",
    CONF_ACCESS_TOKEN: "test_access_token",
    CONF_REFRESH_TOKEN: "test_refresh_token",
}

invalid_user_input = {
    CONF_API_KEY: "api_key",
    CONF_ACCESS_TOKEN: "invalid_token",
    CONF_REFRESH_TOKEN: "invalid_token",
}


async def test_user_flow_success(
    hass: HomeAssistant, appliances: AsyncMock, mock_token_manager: AsyncMock
) -> None:
    """Test a successful user config flow."""

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    assert result["type"] is data_entry_flow.FlowResultType.FORM
    assert result["errors"] == {}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=valid_user_input
    )

    assert result["type"] is data_entry_flow.FlowResultType.CREATE_ENTRY
    assert result["title"] == "Electrolux for mock@email.com"
    assert result["data"] == valid_user_input
    assert result["result"].unique_id == "mock_user_id"


async def test_config_flow_injects_ha_websession(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_token_manager: AsyncMock,
) -> None:
    """Test config flow injects HA's shared aiohttp ClientSession into SDK classes."""
    expected_session = async_get_clientsession(hass)
    with (
        patch(
            "custom_components.electrolux_pro.config_flow.ApplianceClient",
            return_value=appliances,
        ) as client_cls,
        patch(
            "custom_components.electrolux_pro.config_flow.TokenManager",
            return_value=mock_token_manager,
        ) as tm_cls,
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], user_input=valid_user_input
        )

    assert result["type"] is data_entry_flow.FlowResultType.CREATE_ENTRY
    assert tm_cls.call_args.kwargs["session"] is expected_session
    assert all(
        call.kwargs["session"] is expected_session
        for call in client_cls.call_args_list
    )


async def test_user_flow_invalid_auth(
    hass: HomeAssistant, appliances: AsyncMock, mock_token_manager: AsyncMock
) -> None:
    """Test an invalid auth config flow."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    assert result["type"] is data_entry_flow.FlowResultType.FORM

    mock_token_manager.ensure_credentials.side_effect = InvalidCredentialsException

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input=invalid_user_input,
    )

    assert result["type"] is data_entry_flow.FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}

    mock_token_manager.ensure_credentials.side_effect = None

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=valid_user_input
    )

    assert result["type"] is data_entry_flow.FlowResultType.CREATE_ENTRY
    assert result["title"] == "Electrolux for mock@email.com"
    assert result["data"] == valid_user_input
    assert result["result"].unique_id == "mock_user_id"


async def test_user_flow_bad_credentials(
    hass: HomeAssistant, appliances: AsyncMock, mock_token_manager: AsyncMock
) -> None:
    """Test an invalid auth config flow."""

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    assert result["type"] is data_entry_flow.FlowResultType.FORM

    appliances.test_connection.side_effect = BadCredentialsException()

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input=invalid_user_input,
    )

    assert result["type"] is data_entry_flow.FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}

    appliances.test_connection.side_effect = None

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=valid_user_input
    )

    assert result["type"] is data_entry_flow.FlowResultType.CREATE_ENTRY
    assert result["title"] == "Electrolux for mock@email.com"
    assert result["data"] == valid_user_input
    assert result["result"].unique_id == "mock_user_id"


async def test_user_flow_failed_connection(
    hass: HomeAssistant, appliances: AsyncMock, mock_token_manager: AsyncMock
) -> None:
    """Test an invalid auth config flow."""

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    assert result["type"] is data_entry_flow.FlowResultType.FORM

    appliances.test_connection.side_effect = FailedConnectionException()

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input=invalid_user_input,
    )

    assert result["type"] is data_entry_flow.FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}

    appliances.test_connection.side_effect = None

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=valid_user_input
    )

    assert result["type"] is data_entry_flow.FlowResultType.CREATE_ENTRY
    assert result["title"] == "Electrolux for mock@email.com"
    assert result["data"] == valid_user_input
    assert result["result"].unique_id == "mock_user_id"


async def test_user_flow_duplicate_entry(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_token_manager: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test an invalid auth config flow."""
    mock_config_entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    assert result["type"] is data_entry_flow.FlowResultType.FORM

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input=valid_user_input,
    )

    assert result["type"] is data_entry_flow.FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reauth_successful(
    hass: HomeAssistant,
    mock_appliance_client: AsyncMock,
    mock_token_manager: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test the reauth step succeeds and updates the config entry."""
    mock_config_entry.add_to_hass(hass)

    result = await mock_config_entry.start_reauth_flow(hass)

    assert result["type"] is data_entry_flow.FlowResultType.FORM
    assert result["step_id"] == "reauth_confirm"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=valid_user_input
    )

    assert result["type"] is data_entry_flow.FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"

    assert mock_config_entry.data == valid_user_input


@pytest.mark.parametrize(
    ("exception", "error_name"),
    [
        (InvalidCredentialsException(), "invalid_auth"),
    ],
)
async def test_reauth_missing_credentials_error(
    hass: HomeAssistant,
    mock_appliance_client: AsyncMock,
    mock_token_manager: AsyncMock,
    mock_config_entry: MockConfigEntry,
    exception: Exception,
    error_name: str,
) -> None:
    """Test reauth flow with invalid authentication."""
    mock_config_entry.add_to_hass(hass)

    result = await mock_config_entry.start_reauth_flow(hass)

    assert result["type"] is data_entry_flow.FlowResultType.FORM
    assert result["step_id"] == "reauth_confirm"

    mock_token_manager.ensure_credentials.side_effect = exception

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=invalid_user_input
    )

    assert result["type"] is data_entry_flow.FlowResultType.FORM
    assert result["step_id"] == "reauth_confirm"
    assert result["errors"] == {"base": error_name}

    mock_token_manager.ensure_credentials.side_effect = None

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=valid_user_input
    )

    assert result["type"] is data_entry_flow.FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"

    assert mock_config_entry.data == valid_user_input


@pytest.mark.parametrize(
    ("exception", "error_name"),
    [
        (BadCredentialsException(), "invalid_auth"),
        (FailedConnectionException(), "cannot_connect"),
    ],
)
async def test_reauth_connection_error(
    hass: HomeAssistant,
    mock_appliance_client: AsyncMock,
    mock_token_manager: AsyncMock,
    mock_config_entry: MockConfigEntry,
    exception: Exception,
    error_name: str,
) -> None:
    """Test reauth flow with bad credentials."""
    mock_config_entry.add_to_hass(hass)

    result = await mock_config_entry.start_reauth_flow(hass)

    assert result["type"] is data_entry_flow.FlowResultType.FORM
    assert result["step_id"] == "reauth_confirm"

    mock_appliance_client.test_connection.side_effect = exception

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=invalid_user_input
    )

    assert result["type"] is data_entry_flow.FlowResultType.FORM
    assert result["step_id"] == "reauth_confirm"

    mock_appliance_client.test_connection.side_effect = None

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=valid_user_input
    )

    assert result["type"] is data_entry_flow.FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"

    assert mock_config_entry.data == valid_user_input


async def test_reauth_mismatched_entry(
    hass: HomeAssistant,
    mock_appliance_client: AsyncMock,
    mock_token_manager: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test reauth flow mismatched user id error."""
    mock_config_entry.add_to_hass(hass)

    result = await mock_config_entry.start_reauth_flow(hass)

    assert result["type"] is data_entry_flow.FlowResultType.FORM
    assert result["step_id"] == "reauth_confirm"

    mock_token_manager.get_user_id.return_value = "different_user_id"
    mock_appliance_client.test_connection.side_effect = None

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=valid_user_input
    )

    assert result["type"] is data_entry_flow.FlowResultType.ABORT
    assert result["reason"] == "unique_id_mismatch"


@pytest.mark.usefixtures("mock_appliance_client", "mock_token_manager")
async def test_reconfigure_successful(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test the reconfigure step succeeds and updates the config entry."""
    mock_config_entry.add_to_hass(hass)

    result = await mock_config_entry.start_reconfigure_flow(hass)

    assert result["type"] is data_entry_flow.FlowResultType.FORM
    assert result["step_id"] == "reconfigure"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=valid_user_input
    )

    assert result["type"] is data_entry_flow.FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"

    assert mock_config_entry.data == valid_user_input


def _get_ensure_credentials(*, mock_token_manager: AsyncMock, **_) -> AsyncMock:
    """Get the ensure_credentials method from the mock token manager."""
    return mock_token_manager.ensure_credentials


def _get_test_connection(*, mock_appliance_client: AsyncMock, **_) -> AsyncMock:
    """Get the test_connection method from the mock appliance client."""
    return mock_appliance_client.test_connection


@pytest.mark.parametrize(
    ("get_mock", "exception", "error_name"),
    [
        (_get_ensure_credentials, InvalidCredentialsException(), "invalid_auth"),
        (_get_test_connection, BadCredentialsException(), "invalid_auth"),
        (_get_test_connection, FailedConnectionException(), "cannot_connect"),
    ],
)
async def test_reconfigure_error(
    hass: HomeAssistant,
    mock_appliance_client: AsyncMock,
    mock_token_manager: AsyncMock,
    mock_config_entry: MockConfigEntry,
    get_mock: Callable[..., AsyncMock],
    exception: Exception,
    error_name: str,
) -> None:
    """Test reconfigure flow with bad credentials."""
    mock_config_entry.add_to_hass(hass)

    result = await mock_config_entry.start_reconfigure_flow(hass)

    assert result["type"] is data_entry_flow.FlowResultType.FORM
    assert result["step_id"] == "reconfigure"

    get_mock(
        mock_appliance_client=mock_appliance_client,
        mock_token_manager=mock_token_manager,
    ).side_effect = exception

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=invalid_user_input
    )

    assert result["type"] is data_entry_flow.FlowResultType.FORM
    assert result["step_id"] == "reconfigure"
    assert result["errors"] == {"base": error_name}

    get_mock(
        mock_appliance_client=mock_appliance_client,
        mock_token_manager=mock_token_manager,
    ).side_effect = None

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=valid_user_input
    )

    assert result["type"] is data_entry_flow.FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"

    assert mock_config_entry.data == valid_user_input


@pytest.mark.usefixtures("mock_appliance_client")
async def test_reconfigure_mismatched_entry(
    hass: HomeAssistant,
    mock_token_manager: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test reconfigure flow mismatched user id error."""
    mock_config_entry.add_to_hass(hass)

    result = await mock_config_entry.start_reconfigure_flow(hass)

    assert result["type"] is data_entry_flow.FlowResultType.FORM
    assert result["step_id"] == "reconfigure"

    mock_token_manager.get_user_id.return_value = "different_user_id"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=valid_user_input
    )

    assert result["type"] is data_entry_flow.FlowResultType.ABORT
    assert result["reason"] == "unique_id_mismatch"


async def test_user_flow_persists_rotated_tokens(
    hass: HomeAssistant,
    appliances: AsyncMock,
    mock_token_manager: AsyncMock,
) -> None:
    """Test rotated tokens from TokenManager callback are saved on create/update."""
    captured_callback: Callable[[str, str, str], None] | None = None

    def _capture_tm(**kwargs: object) -> AsyncMock:
        nonlocal captured_callback
        cb = kwargs.get("on_token_update")
        assert callable(cb)
        captured_callback = cb  # type: ignore[assignment]
        return mock_token_manager

    async def _rotate_on_test() -> None:
        assert captured_callback is not None
        captured_callback("rotated_access", "rotated_refresh", "test_api_key")

    appliances.test_connection.side_effect = _rotate_on_test

    with (
        patch(
            "custom_components.electrolux_pro.config_flow.ApplianceClient",
            return_value=appliances,
        ),
        patch(
            "custom_components.electrolux_pro.config_flow.TokenManager",
            side_effect=_capture_tm,
        ),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], user_input=valid_user_input
        )

    assert result["type"] is data_entry_flow.FlowResultType.CREATE_ENTRY
    assert result["data"] == {
        CONF_API_KEY: "test_api_key",
        CONF_ACCESS_TOKEN: "rotated_access",
        CONF_REFRESH_TOKEN: "rotated_refresh",
    }


async def test_reauth_and_reconfigure_persist_rotated_tokens(
    hass: HomeAssistant,
    mock_appliance_client: AsyncMock,
    mock_token_manager: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test rotated tokens are saved during reauth and reconfigure flows."""
    mock_config_entry.add_to_hass(hass)
    captured_callback: Callable[[str, str, str], None] | None = None

    def _capture_tm(**kwargs: object) -> AsyncMock:
        nonlocal captured_callback
        cb = kwargs.get("on_token_update")
        assert callable(cb)
        captured_callback = cb  # type: ignore[assignment]
        return mock_token_manager

    with patch(
        "custom_components.electrolux_pro.config_flow.TokenManager",
        side_effect=_capture_tm,
    ):
        # Reauth
        async def _rotate_reauth() -> None:
            assert captured_callback is not None
            captured_callback("reauth_access", "reauth_refresh", "test_api_key")

        mock_appliance_client.test_connection.side_effect = _rotate_reauth
        result = await mock_config_entry.start_reauth_flow(hass)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], user_input=valid_user_input
        )
        assert result["type"] is data_entry_flow.FlowResultType.ABORT
        assert result["reason"] == "reauth_successful"
        assert mock_config_entry.data == {
            CONF_API_KEY: "test_api_key",
            CONF_ACCESS_TOKEN: "reauth_access",
            CONF_REFRESH_TOKEN: "reauth_refresh",
        }

        # Reconfigure
        async def _rotate_reconfigure() -> None:
            assert captured_callback is not None
            captured_callback("reconf_access", "reconf_refresh", "test_api_key")

        mock_appliance_client.test_connection.side_effect = _rotate_reconfigure
        result = await mock_config_entry.start_reconfigure_flow(hass)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], user_input=valid_user_input
        )
        assert result["type"] is data_entry_flow.FlowResultType.ABORT
        assert result["reason"] == "reconfigure_successful"
        assert mock_config_entry.data == {
            CONF_API_KEY: "test_api_key",
            CONF_ACCESS_TOKEN: "reconf_access",
            CONF_REFRESH_TOKEN: "reconf_refresh",
        }
