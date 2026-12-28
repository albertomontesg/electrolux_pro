# Troubleshooting & Known Limitations

## Known Limitations

- **Cloud Dependency:** All communication goes through the official Electrolux Group Developer Portal cloud API (there is no local LAN protocol). If internet access or the Electrolux cloud is unreachable, entities become `unavailable` and recover automatically once connectivity returns.
- **Physical Remote-Start Safety Lock:** On most ovens, dryers, dishwashers, and washers, Electrolux firmware requires physically enabling **Remote Start** on the appliance control panel before remote commands (`start`, program changes, or certain switches) are accepted. Opening the door often resets remote control to `disabled` or `not_safety_relevant_enabled` for safety.
- **Program-Locked Parameters:** Some controls (such as Dryer `timed_drying`) are only editable when a compatible program is selected. When locked (`min == max`), the entity cleanly reports `unavailable`.
- **Single-Use Refresh Tokens:** Electrolux Developer Portal refresh tokens can only be redeemed once. Sharing one token pair across two running integrations or two Home Assistant instances will immediately invalidate the other instance's session.
- **Disabled-by-Default Entities:** Set-once configuration controls and high-churn diagnostic telemetry are disabled by default to keep your Recorder database lean. Enable any entity individually from the device page in Home Assistant.

---

## Common Issues & Fixes

### 1. Entities Show `unavailable`
- Check **`binary_sensor.<appliance>_connection_state`**:
  - If `off`, the physical appliance is powered off or disconnected from Wi-Fi (common on dishwashers that fully power down after a cycle). Operational entities intentionally report `unavailable` until the appliance reconnects.
  - If `on` while `binary_sensor.electrolux_cloud_api` is `off`, there is a transient cloud API outage; Home Assistant retries automatically.

### 2. Commands Fail with "Remote control is disabled"
- Check **`sensor.<appliance>_remote_control`**. Enable Remote Start on the physical appliance panel (and verify the door is closed) before retrying.

### 3. Authentication Failed / Reauthentication Prompt
- Open the Reauthentication notification in **Settings → Devices & Services** (or click `⋮ → Reconfigure`), generate a fresh API Key + Access Token + Refresh Token at [developer.electrolux.one/generateToken](https://developer.electrolux.one/generateToken), and submit them. Ensure no other integration is sharing that same token pair.

### 4. Removing an Old / Replaced Appliance
- Appliances removed from your Electrolux mobile app are automatically cleaned up on SSE reconnect or within 30 minutes via periodic reconciliation. You can also manually delete any stale device from its Device page (**Delete device**).

---

## Downloading Diagnostics & Enabling Debug Logging

- **Diagnostics:** Go to **Settings → Devices & Services → Electrolux Pro** and click **Download diagnostics** (or open a specific appliance's Device page → **Download diagnostics**). All tokens, API keys, emails, appliance IDs, MAC addresses, and serial numbers are automatically redacted.
- **Debug Logging:** Add to `configuration.yaml` (or enable via the integration's **Enable debug logging** button):

```yaml
logger:
  default: info
  logs:
    custom_components.electrolux_pro: debug
    electrolux_group_developer_sdk: debug
```
