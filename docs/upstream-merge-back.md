# Upstream Merge-Back Guide

Electrolux Pro is intentionally structured on top of official Home Assistant Core `homeassistant/components/electrolux` so changes can be upstreamed cleanly in focused PRs:

- `DOMAIN = "electrolux_pro"` is isolated exclusively in `custom_components/electrolux_pro/const.py`.
- The `Electrolux Cloud` service hub device is isolated in `custom_components/electrolux_pro/cloud_device.py`.
- Git history on `main` is organized into atomic, topic-scoped commits.

## Recommended 5-PR Upstream Sequence

1. **PR 1 → `electrolux-oss/electrolux-group-developer-sdk`:**
   - Optional `aiohttp.ClientSession` injection (`client_util.py`, `token_manager.py`, `appliance_client.py`).
   - Routine SSE close log de-noising (`DEBUG`/`INFO`) + healthy-stream backoff reset (`>60s`).
   - Extended typed capability helpers & command builders for `SOAppliance`, `TDAppliance`, `DWAppliance`, and `ApplianceData`.
2. **PR 2 → `home-assistant/core` (Bugfixes):**
   - `SOAppliance` cavity & food probe temperature `device_class=TEMPERATURE`, `state_class=MEASUREMENT`, `UnitOfTemperature.CELSIUS`.
   - `select.py`: route commands via `coordinator.send_command()`, fix swapped `SHIRTS_PR_BUSINESSSHIRT`, add `COTTON_PR_ECO` + 31 `GUIDED_*` oven programs.
   - `binary_sensor.py`: `BinarySensorDeviceClass.LOCK` on `ui_lock_mode`.
3. **PR 3 → `home-assistant/core` (Maintenance Alerts & Extended Controls):**
   - Maintenance `PROBLEM` binary sensors (`salt_missing`, `rinse_aid_low`, `cleaning_reminder`, `descaling_reminder`) + lean `alert` (`active_alerts`).
   - Extended `SO`/`TD`/`DW` switches (incl. `switch.<dryer>_power`), numbers, selects, buttons, and 18 LTS sensors.
4. **PR 4 → `home-assistant/core` (Silver & Gold Compliance):**
   - `PARALLEL_UPDATES`, `EntityCategory`, strict offline `available` + transition-only offline/online logging, `diagnostics.py`, rich `DeviceInfo`, `async_remove_config_entry_device`, periodic device reconciliation, translated startup exceptions, listener rollback, and docs.
5. **PR 5 → `home-assistant/core` (Platinum):**
   - `inject-websession` (`async_get_clientsession(hass)`), concurrent startup snapshot reuse, `.strict-typing` (`mypy --strict`), and `"quality_scale": "platinum"`.
