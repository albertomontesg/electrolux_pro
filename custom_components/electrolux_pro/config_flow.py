"""Config flow for Electrolux integration."""

from collections.abc import Mapping
import logging
from typing import Any, override

from electrolux_group_developer_sdk.auth.invalid_credentials_exception import (
    InvalidCredentialsException,
)
from electrolux_group_developer_sdk.auth.token_manager import TokenManager
from electrolux_group_developer_sdk.client.appliance_client import ApplianceClient
from electrolux_group_developer_sdk.client.bad_credentials_exception import (
    BadCredentialsException,
)
from electrolux_group_developer_sdk.client.failed_connection_exception import (
    FailedConnectionException,
)
import probatio

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_ACCESS_TOKEN, CONF_API_KEY
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import CONF_REFRESH_TOKEN, DOMAIN, USER_AGENT

_LOGGER: logging.Logger = logging.getLogger(__name__)


class ElectroluxConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for the Electrolux integration."""

    VERSION = 1
    MINOR_VERSION = 1

    @override
    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step of the config flow."""
        errors: dict[str, str] = {}

        if user_input is not None:
            try:
                session = async_get_clientsession(self.hass)
                token_manager, token_data = await _authenticate_user(
                    self.hass, user_input
                )
                client = ApplianceClient(
                    token_manager=token_manager,
                    external_user_agent=USER_AGENT,
                    session=session,
                )
                email = (await client.get_user_email()).email
            except InvalidCredentialsException, BadCredentialsException:
                errors["base"] = "invalid_auth"
            except FailedConnectionException:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(token_manager.get_user_id())
                self._abort_if_unique_id_configured()

            if not errors:
                return self.async_create_entry(
                    title=f"Electrolux for {email}",
                    data=token_data,
                )

        return self._show_form(step_id="user", errors=errors)

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Perform reauthentication upon an API error."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Dialog that informs the user that reauthentication is required."""
        errors: dict[str, str] = {}

        if user_input:
            try:
                token_manager, token_data = await _authenticate_user(
                    self.hass, user_input
                )
            except InvalidCredentialsException, BadCredentialsException:
                errors["base"] = "invalid_auth"
            except FailedConnectionException:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(token_manager.get_user_id())
                self._abort_if_unique_id_mismatch()
                return self.async_update_reload_and_abort(
                    self._get_reauth_entry(),
                    data_updates=token_data,
                )

        return self._show_form(step_id="reauth_confirm", errors=errors)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle reconfiguration of the integration."""
        errors: dict[str, str] = {}

        if user_input:
            try:
                token_manager, token_data = await _authenticate_user(
                    self.hass, user_input
                )
            except InvalidCredentialsException, BadCredentialsException:
                errors["base"] = "invalid_auth"
            except FailedConnectionException:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(token_manager.get_user_id())
                self._abort_if_unique_id_mismatch()
                return self.async_update_reload_and_abort(
                    self._get_reconfigure_entry(),
                    data_updates=token_data,
                )

        return self._show_form(step_id="reconfigure", errors=errors)

    def _show_form(self, step_id: str, errors: dict[str, str]) -> ConfigFlowResult:
        return self.async_show_form(
            step_id=step_id,
            data_schema=probatio.Schema(
                {
                    probatio.Required(probatio.Secret(CONF_API_KEY)): str,
                    probatio.Required(probatio.Secret(CONF_ACCESS_TOKEN)): str,
                    probatio.Required(probatio.Secret(CONF_REFRESH_TOKEN)): str,
                }
            ),
            errors=errors,
            description_placeholders={
                "portal_link": "https://developer.electrolux.one/generateToken"
            },
        )


async def _authenticate_user(
    hass: HomeAssistant, user_input: Mapping[str, Any]
) -> tuple[TokenManager, dict[str, str]]:
    session = async_get_clientsession(hass)
    token_data: dict[str, str] = {
        CONF_API_KEY: str(user_input[CONF_API_KEY]),
        CONF_ACCESS_TOKEN: str(user_input[CONF_ACCESS_TOKEN]),
        CONF_REFRESH_TOKEN: str(user_input[CONF_REFRESH_TOKEN]),
    }

    def _on_token_update(access_token: str, refresh_token: str, api_key: str) -> None:
        token_data[CONF_ACCESS_TOKEN] = access_token
        token_data[CONF_REFRESH_TOKEN] = refresh_token
        token_data[CONF_API_KEY] = api_key

    token_manager = TokenManager(
        access_token=token_data[CONF_ACCESS_TOKEN],
        refresh_token=token_data[CONF_REFRESH_TOKEN],
        api_key=token_data[CONF_API_KEY],
        on_token_update=_on_token_update,
        session=session,
    )

    token_manager.ensure_credentials()

    appliance_client = ApplianceClient(
        token_manager=token_manager,
        external_user_agent=USER_AGENT,
        session=session,
    )

    # Test a connection in the config flow
    await appliance_client.test_connection()

    return token_manager, token_data
