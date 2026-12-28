# Electrolux Pro for Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![Quality Scale](https://img.shields.io/badge/HA%20Quality%20Scale-Platinum-blueviolet.svg)](custom_components/electrolux_pro/quality_scale.yaml)

**Electrolux Pro** (`electrolux_pro`) is a standalone, non-shadowing Home Assistant HACS custom integration for **Electrolux**, **AEG**, **Frigidaire**, and **+Home** smart appliances using the official [Electrolux Group Developer Portal API](https://developer.electrolux.one).

Built directly on top of Home Assistant Core's official `electrolux` architecture and architected to **Platinum (54/54)** Integration Quality Scale standards, Electrolux Pro exposes full real device controls, maintenance alert binary sensors, 18 Long-Term Statistics sensors, strict offline `unavailable` semantics, shared websession pooling, and redacted diagnostics — without shadowing built-in HA Core `electrolux`.

---

## Use Cases

- **Laundry & dishwasher completion alerts:** Trigger push or voice notifications when `sensor.<appliance>_appliance_state` transitions from `running` to `end_of_cycle` (locale-independent lowercase `ENUM` states).
- **Automated utility-room ventilation:** Run an exhaust fan while `sensor.dryer_appliance_state` is `running` and keep it running for 30 minutes after cycle end to clear humidity.
- **Proactive appliance maintenance:** Group diagnostic `PROBLEM` binary sensors (`salt_missing`, `rinse_aid_low`, `cleaning_reminder`, `descaling_reminder`, and lean `alert`) into a maintenance helper to alert before a wash or bake fails.
- **Voice & dashboard kitchen control:** Control oven and steam-oven cavity lights natively as `light` entities, monitor cavity and food-probe temperatures with Long-Term Statistics, and set target temperatures, timers, and `GUIDED_*` cooking programs.
- **Long-term usage tracking:** Track cumulative tumble-dryer cycles, working hours, dishwasher cycle counts, and oven temperature curves natively in Home Assistant Long-Term Statistics.

---

## Supported Devices

Electrolux Pro supports all appliance families backed by the official Electrolux Group Developer Portal API across Electrolux, AEG, Frigidaire, and +Home brands:

| Category | Appliance Type | Highlights |
| :--- | :--- | :--- |
| **Structured Ovens & Steam Ovens** | `SO` | Cavity & food probe temperatures (LTS), target temp/probe/duration/delayed start, `GUIDED_*` + standard programs, native `light` cavity light, `cleaning_reminder`, `descaling_reminder`, `water_tray`, `water_tank_level`, `preheat_complete`, `child_lock`, sound/display/clock/language/water hardness config |
| **Standard Ovens** | `OV` | Cavity & food probe temperatures (LTS), target temperature, cavity light, programs, door, start/stop, timers |
| **Tumble Dryers** | `TD` | Consolidated `switch.<dev>_power`, `COTTON_PR_ECO` + full care programs, dryness/humidity/steam selects, anti-crease, program-aware `timed_drying` (automatically `unavailable` when locked), delayed start, finish-in, eco/night/quick/reverse+ switches, child lock, total cycles & total working time (LTS), load weight & DWYW diagnostics |
| **Dishwashers** | `DW` | `salt_missing` & `rinse_aid_low` alerts, programs, clamped `delayed_start` (`>= 0`), auto door opener, extra dry/power/silent, glass care, one rack, sanitize, spray zone, zone clean, rinse aid level, display/sound/key tone config, total cycles & eco/energy/water scores (LTS) |
| **Washers & Washer-Dryers** | `WM`, `WD` | Programs, temperature, spin speed, door, cycle phase, start/pause/resume/stop, timers |
| **Hobs & Range Hoods** | `HB`, `HD` | Per-zone pot detection & residual heat, child lock, hood fan speed/state, dimmable hood light, charcoal filter |
| **Refrigerators & Freezers** | `CR` | Per-cavity target temperature, door sensors, air & water filter states, UI lock |
| **Air Purifiers, ACs & Dehumidifiers** | `AP`, `AC`, `DAMAC`, `DH` | Native `fan`, `climate`, and `humidifier` entities, PM1/PM2.5/PM10/TVOC air quality (LTS) |
| **Robot Vacuums** | `RVC` | Native `vacuum` entity with interactive/memory map segment cleaning, fan modes, battery (LTS) |
| **Electrolux Cloud Service Hub** | `service` | Dedicated `Electrolux Cloud` service hub device with diagnostic `API` and `Live stream` connectivity binary sensors (`via_device_id` parent for all appliances) |

See [docs/supported-functions.md](docs/supported-functions.md) for the complete platform-by-platform entity matrix.

---

## Installation Instructions

### Prerequisites

1. Pair your appliances in the official **Electrolux**, **AEG**, or **Frigidaire** mobile app.
2. Sign in to the [Electrolux Group Developer Portal](https://developer.electrolux.one/generateToken) with the **same account** used in the mobile app.
3. Generate an **API Key**, **Access Token**, and **Refresh Token**.

> [!IMPORTANT]
> Electrolux Developer Portal refresh tokens are **single-use**. If you run Electrolux Pro side-by-side with another Electrolux integration during migration, generate a **separate** API key and token pair for Electrolux Pro.

### Install via HACS

1. Open **HACS** → **Integrations** → menu (`⋮`) → **Custom repositories**.
2. Add `https://github.com/albertomontesg/electrolux_pro` with category **Integration**.
3. Search for **Electrolux Pro**, install it, and restart Home Assistant.
4. Go to **Settings** → **Devices & Services** → **Add Integration** → search for **Electrolux Pro**.

---

## Installation Parameters

| Parameter | Required | Description |
| :--- | :---: | :--- |
| **API key** | Yes | Developer Portal API key generated at `developer.electrolux.one`. |
| **Access token** | Yes | Initial OAuth access token paired with the API key. |
| **Refresh token** | Yes | Single-use OAuth refresh token automatically rotated and persisted by Home Assistant on renewal. |

To update credentials later without removing entities or history, use **Settings → Devices & Services → Electrolux Pro → Reconfigure** (or follow the automatic **Reauthentication** prompt if tokens expire).

---

## Data Updates

Electrolux Pro operates as a **Cloud Push (`cloud_push`)** integration:

- **Real-time updates:** A persistent Server-Sent Events (SSE) stream receives appliance property deltas instantaneously and updates coordinator state without polling.
- **Shared HTTP pooling:** All REST requests, token refreshes, and SSE streams share Home Assistant's pooled `aiohttp.ClientSession` (`inject-websession`).
- **Fast concurrent startup:** Initial startup reuses the appliance state snapshot fetched during discovery and initializes coordinators concurrently (eliminating redundant startup state requests and slow-setup warnings).
- **Dynamic & stale device reconciliation:** Newly paired appliances are added automatically and removed appliances are cleaned up both on SSE reconnect and via a lightweight 30-minute background reconciliation check. Stale devices can also be removed manually from the device page.
- **Strict offline availability:** When an appliance disconnects from the cloud, all operational entities transition deterministically to `unavailable` (logging once per disconnect/reconnect transition), while the diagnostic `Connection state` binary sensor remains available and reports `off`.

---

## Documentation

- [Supported Functions & Entity Matrix](docs/supported-functions.md)
- [Automation & Dashboard Examples](docs/examples.md)
- [Troubleshooting & Known Limitations](docs/troubleshooting.md)
- [Upstream Merge-Back Guide](docs/upstream-merge-back.md)

---

## Removal Instructions

1. Go to **Settings** → **Devices & Services** → **Electrolux Pro**.
2. Open the overflow menu (`⋮`) on the config entry and select **Delete**.
3. Uninstall **Electrolux Pro** from **HACS** and restart Home Assistant.
4. *(Optional)* Revoke the API key in the [Electrolux Group Developer Portal](https://developer.electrolux.one).
