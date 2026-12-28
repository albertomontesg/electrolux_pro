# Upstream Merge-Back Guide

`electrolux_pro` is intentionally seeded from official Home Assistant Core `homeassistant/components/electrolux` (`dev` @ `5704522`) with clean architectural separation so improvements can be contributed back upstream in **5 focused pull requests**:

| PR | Target Repository | Scope |
| :-: | :--- | :--- |
| **PR 1** | `electrolux-oss/electrolux-group-developer-sdk` | Optional `aiohttp.ClientSession` injection (`client_util.py`, `token_manager.py`, `appliance_client.py`), clean single-line SSE close logging + healthy-stream backoff reset, and typed `SO`/`TD`/`DW` extended helpers & command builders. |
| **PR 2** | `home-assistant/core` | Core bugfixes: `SOAppliance` cavity & food probe temperature `device_class`/`state_class`/`°C`, `select.py` routing through `coordinator.send_command()`, fixed swapped `"SHIRTS_PR_BUSINESSSHIRT"` mapping, `COTTON_PR_ECO` + `GUIDED_*` oven programs, `ui_lock_mode` `BinarySensorDeviceClass.LOCK`. |
| **PR 3** | `home-assistant/core` | Maintenance alert `binary_sensor`s (`salt_missing`, `rinse_aid_low`, `cleaning_reminder`, `descaling_reminder`, lean `alert`), `switch.dryer_power`, extended `SO`/`TD`/`DW` controls & 18 LTS sensors with `EntityCategory` and `entity_registry_enabled_default=False` curation. |
| **PR 4** | `home-assistant/core` | Silver & Gold rules: strict offline `available` + transition-only offline/online logging, `PARALLEL_UPDATES` across all 11 platforms, `diagnostics.py`, rich `DeviceInfo` (`sw_version`/`hw_version`/`model_id`), `async_remove_config_entry_device`, periodic dynamic/stale reconciliation, translated startup exceptions, listener rollback, documentation. |
| **PR 5** | `home-assistant/core` | Platinum rules: `inject-websession`, concurrent startup reusing initial appliance snapshots, `.strict-typing` (`mypy --strict`), and `"quality_scale": "platinum"`. |

## Isolating Custom-Only Bits

- `DOMAIN = "electrolux_pro"` is isolated in `custom_components/electrolux_pro/const.py`.
- The optional **Electrolux Cloud** service hub device (`API` + `Live stream` sensors) is isolated in `custom_components/electrolux_pro/cloud_device.py`.
- When upstreaming PRs 2–5 to `home-assistant/core`, drop `cloud_device.py` (unless Core adopts it) and keep `DOMAIN = "electrolux"` + the PyPI requirement `electrolux-group-developer-sdk==0.8.0` in `manifest.json`.
