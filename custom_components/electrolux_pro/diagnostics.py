"""Diagnostics support for Electrolux Pro integration."""

from __future__ import annotations

from typing import Any

from electrolux_group_developer_sdk.client.appliances.appliance_data import (
    ApplianceData,
)

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_ACCESS_TOKEN, CONF_API_KEY
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

from .const import CONF_REFRESH_TOKEN, DOMAIN
from .coordinator import ElectroluxConfigEntry, ElectroluxDataUpdateCoordinator

TO_REDACT: set[str] = {
    CONF_ACCESS_TOKEN,
    CONF_API_KEY,
    CONF_REFRESH_TOKEN,
    "access_token",
    "api_key",
    "applianceId",
    "email",
    "macAddress",
    "refresh_token",
    "serialNumber",
    "userId",
}


def _serialize_appliance(
    appliance_data: ApplianceData,
    coordinator: ElectroluxDataUpdateCoordinator | None,
) -> dict[str, Any]:
    """Serialize appliance details, capabilities, and latest state for diagnostics."""
    state = coordinator.data if coordinator is not None else appliance_data.state
    return {
        "appliance": appliance_data.appliance.model_dump(mode="json"),
        "details": (
            appliance_data.details.model_dump(mode="json")
            if appliance_data.details is not None
            else None
        ),
        "state": state.model_dump(mode="json") if state is not None else None,
        "coordinator": {
            "last_update_success": (
                coordinator.last_update_success if coordinator is not None else None
            ),
            "appliance_connected": (
                coordinator.appliance_connected if coordinator is not None else None
            ),
        },
    }


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: ElectroluxConfigEntry,
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    runtime_data = entry.runtime_data
    appliances_diag = [
        _serialize_appliance(
            appliance_data,
            runtime_data.coordinators.get(appliance_data.appliance.applianceId),
        )
        for appliance_data in runtime_data.appliances
    ]
    return async_redact_data(
        {
            "entry": {
                "entry_id": entry.entry_id,
                "title": entry.title,
                "data": dict(entry.data),
            },
            "appliance_count": len(runtime_data.appliances),
            "appliances": appliances_diag,
        },
        TO_REDACT,
    )


async def async_get_device_diagnostics(
    hass: HomeAssistant,
    entry: ElectroluxConfigEntry,
    device: dr.DeviceEntry,
) -> dict[str, Any]:
    """Return diagnostics for a specific device."""
    runtime_data = entry.runtime_data
    domain_ids = {
        identifier
        for domain, identifier in device.identifiers
        if domain == DOMAIN
    }

    if entry.entry_id in domain_ids:
        return async_redact_data(
            {
                "hub": {
                    "entry_id": entry.entry_id,
                    "appliance_count": len(runtime_data.appliances),
                    "connected_appliances": sum(
                        1
                        for coord in runtime_data.coordinators.values()
                        if coord.appliance_connected
                    ),
                }
            },
            TO_REDACT,
        )

    for appliance_data in runtime_data.appliances:
        appliance_id = appliance_data.appliance.applianceId
        if appliance_id in domain_ids:
            coordinator = runtime_data.coordinators.get(appliance_id)
            return async_redact_data(
                _serialize_appliance(appliance_data, coordinator),
                TO_REDACT,
            )

    return {"error": "device_not_found"}
