# Electrolux Pro for Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)
[![Quality Scale: Platinum](https://img.shields.io/badge/Quality%20Scale-Platinum-e5e4e2.svg)](custom_components/electrolux_pro/quality_scale.yaml)

**Electrolux Pro** (`electrolux_pro`) is a standalone, non-shadowing Home Assistant HACS custom integration for **Electrolux**, **AEG**, **Frigidaire**, and **Husqvarna** connected smart appliances powered by the official [Electrolux Group Developer Portal API](https://developer.electrolux.one).

Built from official Home Assistant Core `homeassistant/components/electrolux` (`dev`) and architected to **Home Assistant Platinum Quality Scale (54/54)** standards, `electrolux_pro` installs cleanly alongside built-in Core `electrolux` (zero Core shadowing) while exposing full native appliance controls, maintenance alerts, Long-Term Statistics (LTS), and an isolated `Electrolux Cloud` connectivity hub device.

---

## Key Highlights

- **Zero Core Shadowing:** Runs under dedicated domain `electrolux_pro` (`DOMAIN` isolated in `const.py`) — never overwrites built-in Core `electrolux`.
- **Real-Time Cloud Push (SSE) + Fast Startup:** Shares Home Assistant's pooled `aiohttp.ClientSession` (`inject-websession`), reuses initial appliance snapshots with bounded concurrent setup, and auto-reconciles added/removed appliances dynamically.
- **Strict Offline Semantics & Clean Logs:** Offline appliances mark operational entities `unavailable` (while `connection_state` stays available reporting `off`) and log **once** on offline/online transitions.
- **Full Native Appliance Controls:**
  - **Ovens & Steamers (`SO`):** Cavity `light`, `GUIDED_*` + standard programs, cavity & food probe temperatures (`°C`, LTS `MEASUREMENT`), target duration, delayed start, probe target temp, child lock, display light, key tone, fast heat-up, sound volume, cleaning & descaling reminders (`PROBLEM`), water tray (`PLUG`), water tank level (`ENUM`), preheat complete.
  - **Tumble Dryers (`TD`):** Unified `switch.<dev>_power`, `COTTON_PR_ECO` + full programs, dryness/humidity/steam selects, anti-crease, program-aware `timed_drying` (automatically `unavailable` when locked), delayed start, finish-in, eco/night/quick/reverse+ switches, child lock, network always-on, cumulative LTS cycle & runtime counters, load weights & DWYW telemetry (disabled by default).
  - **Dishwashers (`DW`):** Salt missing & rinse aid low (`PROBLEM`), full cycle option switches (auto door opener, extra dry/power/silent, glass care, one rack, sanitize, spray zone, zone clean), clamped delayed start (`min: 0`), rinse aid level, display light/floor/end sound/key tone, LTS cycle counter & cycle scores.
  - **All Core Families:** Also supports standard ovens (`OV`), washing machines (`WM`), washer-dryers (`WD`), hobs (`HB`), hoods (`HD`), refrigerators/freezers (`CR`), air purifiers (`AP`), air conditioners (`AC`/`DAMAC`), dehumidifiers (`DH`), and robot vacuums (`RVC`).
- **Lean Alerts & Rich Diagnostics:** Replaces bloated 69-attribute alert blobs with lean `binary_sensor.<dev>_alert` (`PROBLEM`, `active_alerts: [...]`) and moves raw capability/firmware dumps to redacted `diagnostics.py`.
- **18 Long-Term Statistics Sensors:** Proper `SensorStateClass.MEASUREMENT` and `SensorStateClass.TOTAL_INCREASING` across temperatures, cycle counters, working time, weights, moisture, and cycle scores.
- **Electrolux Cloud Service Hub:** Dedicated `Electrolux Cloud` `DeviceEntryType.SERVICE` hub device (`cloud_device.py`) with `API` and `Live stream` diagnostic connectivity sensors and state-aware `icons.json`.

---

## Documentation

| Guide | Covers |
| :--- | :--- |
| [Installation, Parameters & Removal](docs/installation.md) | Prerequisites, Developer Portal credentials, HACS install, Reauth/Reconfigure, clean removal |
| [Supported Devices & Data Updates](docs/supported-devices.md) | Brands, appliance families, entity categories, 18 LTS sensors, and SSE/reconciliation data update model |
| [Supported Functions & Entity Matrix](docs/supported-functions.md) | Complete platform-by-platform control, sensor, maintenance alert, and disabled-by-default inventory |
| [Use Cases & Automation Examples](docs/examples-and-use-cases.md) | Real-world scenarios, laundry/dishwasher completion notifications, maintenance alerts, voice/Assist tips |
| [Troubleshooting & Known Limitations](docs/troubleshooting.md) | Token rotation, single-use refresh tokens, remote-start safety locks, diagnostics download, debug logging |
| [Upstream Merge-Back Guide](docs/upstream-merge-back.md) | Commit structure and 5-PR roadmap for contributing changes back to `electrolux-oss` & `home-assistant/core` |

---

## Quick Installation (HACS)

1. Open **HACS** → **Integrations** → `⋮` (top right) → **Custom repositories**.
2. Add repository URL `https://github.com/albertomontesg/electrolux_pro` with category **Integration**.
3. Install **Electrolux Pro** and restart Home Assistant.
4. Go to **Settings → Devices & Services → Add Integration → Electrolux Pro** and enter your **API Key**, **Access Token**, and **Refresh Token** from [developer.electrolux.one/generateToken](https://developer.electrolux.one/generateToken).

> [!WARNING]
> **Single-Use Refresh Tokens:** Electrolux Developer API refresh tokens are single-use. If running `electrolux_pro` side-by-side with another Electrolux integration during migration, generate a **separate** API key & token pair in the Developer Portal so they do not invalidate each other's refresh token.

---

## Development & Quality Gates

```bash
pytest tests/ --cov=custom_components/electrolux_pro --cov-report=term-missing --cov-fail-under=95
pytest tests/test_config_flow.py --cov=custom_components.electrolux_pro.config_flow --cov-report=term-missing --cov-fail-under=100
mypy --strict custom_components/electrolux_pro
ruff check custom_components/electrolux_pro tests/
```

## License

Apache-2.0 (inherited from Home Assistant Core `homeassistant/components/electrolux`).
