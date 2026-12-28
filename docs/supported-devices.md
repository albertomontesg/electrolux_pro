# Supported Devices, Functions & Data Updates

## Supported Brands & Appliance Families

Electrolux Pro supports connected appliances registered under the **Electrolux**, **AEG**, **Frigidaire**, and **Husqvarna** brands via the official Electrolux Group Developer Portal API:

| Family Code | Appliance Category | Core Platforms |
| :--- | :--- | :--- |
| `SO` | Structured Ovens & Steam Ovens | `sensor`, `binary_sensor`, `light`, `number`, `select`, `switch`, `button` |
| `OV` | Standard Ovens | `sensor`, `binary_sensor`, `light`, `number`, `select`, `button` |
| `TD` | Tumble Dryers | `sensor`, `binary_sensor`, `switch`, `number`, `select`, `button` |
| `DW` | Dishwashers | `sensor`, `binary_sensor`, `switch`, `number`, `select`, `button` |
| `WM` / `WD` | Washing Machines & Washer-Dryers | `sensor`, `binary_sensor`, `select`, `button` |
| `HB` | Hobs / Cooktops | `sensor`, `binary_sensor`, `select`, `switch` |
| `HD` | Range Hoods | `sensor`, `binary_sensor`, `light`, `select` |
| `CR` | Refrigerators & Freezers | `sensor`, `binary_sensor`, `number` |
| `AP` | Air Purifiers | `fan`, `sensor`, `binary_sensor` |
| `AC` / `DAMAC` | Air Conditioners & Portable ACs | `climate`, `binary_sensor` |
| `DH` | Dehumidifiers | `humidifier`, `select`, `binary_sensor` |
| `RVC` | Robot Vacuums (`PUREi9`, `700series`, `Gordias`, `Cybele`) | `vacuum`, `sensor`, `binary_sensor` |
| *Service Hub* | **Electrolux Cloud** (`Developer Cloud API`) | `binary_sensor` (`API`, `Live stream`) |

---

## Supported Functions & Entity Categorization

> For the complete platform-by-platform control, sensor, and 18-LTS-sensor inventory, see [Supported Functions & Entity Matrix](supported-functions.md).

Entities are organized strictly using Home Assistant `EntityCategory` and `entity_registry_enabled_default`:

- **Primary (`EntityCategory = None`, enabled):** Core operational state (`appliance_state`, `cycle_phase`), primary measurements (temperatures, air quality, remaining time), doors, cavity lights, program selects, primary cycle options, start/pause/resume/stop buttons, and `switch.<dryer>_power`.
- **Configuration (`EntityCategory.CONFIG`):**
  - *Enabled:* Everyday preferences such as `child_lock`, `display_light`, `display_on_floor`, `key_sound_tone`, `end_of_cycle_sound`, `fast_heat_up`, `sound_volume`, `rinse_aid_level`, `network_always_on`, `key_tone`.
  - *Disabled by default:* Set-once or niche settings (`language`, `water_hardness`, `clock_style`, `local_time_automatic_mode`, `local_time_offset`, `temperature_unit`, `reminder_time`, `target_*_end_action`, `memory_slot`, `clear_cycle_personalization`). Enable anytime from the device page.
- **Diagnostic (`EntityCategory.DIAGNOSTIC`):**
  - *Enabled:* `connection_state` (always available), `alert` (`PROBLEM` with lean `active_alerts` list), maintenance reminders (`salt_missing`, `rinse_aid_low`, `cleaning_reminder`, `descaling_reminder`), `remote_control`, `total_cycles`, `total_working_time`, and Electrolux Cloud `API` + `Live stream`.
  - *Disabled by default:* High-churn or secondary telemetry (`wifi_signal_quality`, `ota_state`, `process_phase`, `running_time`, `start_at`, `end_at`, `time_left`, `manual_sync`, `total_steam_cycles`, `eco_level`, `soil_level`, `eco_score`, `energy_score`, `water_score`, load weights, DWYW washer-sync telemetry, `maintenance_1_*`, `remote_notification_pending`).

---

## Long-Term Statistics (LTS) Sensors

Electrolux Pro sets proper `SensorStateClass` metadata across **18 Long-Term Statistics sensors** for Oven/Steamer (`SO`), Dryer (`TD`), and Dishwasher (`DW`) (plus air quality and battery sensors on `AP`/`RVC`):

| State Class | Sensors |
| :--- | :--- |
| `measurement` | Oven & Steamer cavity `display_temperature`, `food_probe_temperature`, `running_time`; Dryer `dwyw_wash_load_moisture`, `dwyw_wash_load_weight`, `load_weight`, `measured_load_weight`, `nominal_load_weight`; Dishwasher `eco_score`, `energy_score`, `water_score` |
| `total_increasing` | Dryer `total_cycles`, `total_steam_cycles`, `total_working_time`; Dishwasher `total_cycles` |

---

## How Data Updates Work (`cloud_push`)

1. **Startup:** Validates credentials, fetches the appliance inventory + details + initial state snapshots, and initializes all appliance coordinators concurrently without redundant `get_appliance_state` calls, sharing Home Assistant's pooled `aiohttp.ClientSession`.
2. **Real-Time Push (SSE):** Maintains a persistent Server-Sent Events (SSE) stream to the Electrolux Cloud API. Property changes (temperature, remaining time, door state, cycle phase, alerts, offline status) arrive within ~1–2 seconds without polling.
3. **Reconnect & Periodic Reconciliation:** Whenever the SSE stream opens (and every 30 minutes while open), the integration reconciles the account's appliance list — dynamically adding newly paired appliances and removing deleted ones without requiring a reload or restart.
4. **Commands:** Sending a control command triggers an immediate targeted state refresh so HA reflects the updated appliance state promptly.
