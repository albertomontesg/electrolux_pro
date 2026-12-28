# Troubleshooting & Known Limitations

## Known Limitations

- **Cloud API dependency:** Electrolux appliances communicate exclusively through the Electrolux Group Developer Cloud API (`cloud_push`). There is no local LAN control or local discovery protocol.
- **Single-use refresh tokens:** Each OAuth refresh token can only be used once. Sharing the same API key/token pair across two Home Assistant instances or two Electrolux integrations will invalidate both on the first token refresh. Always generate a dedicated token pair per integration instance.
- **Physical remote-start safety lock:** Due to EU/UL appliance safety regulations, ovens, washers, dryers, and dishwashers require **Remote Control** to be enabled physically on the appliance panel before remote commands (`Start`, program changes, switches) are accepted. If remote control is disabled, Electrolux Pro raises a clear translated `ServiceValidationError`.
- **Program-locked controls:** Some controls (for example, `number.<dryer>_timed_drying` on non-timed programs) are disabled by appliance firmware (`min == max`). Electrolux Pro automatically marks those entities `unavailable` until a compatible program is selected.
- **Offline appliances:** Powered-off appliances (such as dishwashers that power down their Wi-Fi module) report `unavailable` on all operational entities while `binary_sensor.<appliance>_connection_state` remains available with state `off`.

---

## Troubleshooting

### Authentication Expired / Invalid Credentials
If Electrolux Pro detects HTTP `401` or `403`, Home Assistant automatically starts a **Reauthentication Flow**:
1. Open **Settings → Devices & Services → Electrolux Pro**.
2. Click **Reconfigure / Reauthenticate**.
3. Generate a fresh API key, access token, and refresh token at [developer.electrolux.one/generateToken](https://developer.electrolux.one/generateToken) and submit them. Your devices, entities, and history are preserved.

### Appliance Shows `unavailable`
1. Check `binary_sensor.<appliance>_connection_state`: if `off`, the appliance is powered off or disconnected from Wi-Fi.
2. Check `binary_sensor.electrolux_cloud_api` and `binary_sensor.electrolux_cloud_live_stream` on the **Electrolux Cloud** hub device to distinguish local appliance power-off from a cloud API/SSE outage.

### Stale Appliance After Removing It from Your Account
Removed appliances are automatically deleted on the next SSE reconnect or within 30 minutes via periodic reconciliation. You can also remove any inactive appliance immediately via **Settings → Devices & Services → Electrolux Pro → [Device] → Delete**.

### Downloading Diagnostics
Go to **Settings → Devices & Services → Electrolux Pro → ⋮ → Download diagnostics** (or open a specific device and select **Download diagnostics**). All sensitive fields (`api_key`, `access_token`, `refresh_token`, `email`, `serialNumber`, `applianceId`, `macAddress`, `userId`) are automatically redacted.

### Enabling Debug Logging
Add the following to `configuration.yaml` (or enable via **Settings → Devices & Services → Electrolux Pro → Enable debug logging**):

```yaml
logger:
  default: info
  logs:
    custom_components.electrolux_pro: debug
    electrolux_group_developer_sdk: debug
```
