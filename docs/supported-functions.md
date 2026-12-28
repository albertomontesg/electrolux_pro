# Supported Functions & Entity Matrix

All entities follow Home Assistant Platinum standards:
- `has_entity_name = True` with translated names and states (`strings.json` / `translations/en.json`).
- Declarative state-aware icons (`icons.json`, zero Python icon overrides).
- Strict `EntityCategory` assignment (`None` primary, `CONFIG` for writable settings, `DIAGNOSTIC` for read-only health/telemetry/counters).
- Niche, install-once, or high-churn diagnostic entities are disabled by default (`entity_registry_enabled_default = False`) and can be enabled anytime from the Device page.
- Hardware-anchored `unique_id` (`<appliance_id>_<key>`) so rotating API keys never orphans entities.

## Long-Term Statistics (18 LTS Sensors across SO / TD / DW)

| Appliance | Entity | `device_class` | `state_class` | Unit | Enabled by Default |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **Oven / Steamer (`SO`)** | Display temperature | `temperature` | `measurement` | `°C` | Yes |
| **Oven / Steamer (`SO`)** | Food probe temperature | `temperature` | `measurement` | `°C` | Yes |
| **Oven / Steamer (`SO`)** | Running time | `duration` | `measurement` | `s` (display `h`) | No (`DIAGNOSTIC`) |
| **Dryer (`TD`)** | Total cycles | — | `total_increasing` | `cycles` | Yes (`DIAGNOSTIC`) |
| **Dryer (`TD`)** | Total working time | `duration` | `total_increasing` | `s` (display `h`) | Yes (`DIAGNOSTIC`) |
| **Dryer (`TD`)** | Total steam cycles | — | `total_increasing` | `cycles` | No (`DIAGNOSTIC`) |
| **Dryer (`TD`)** | DWYW wash load moisture | `moisture` | `measurement` | `%` | No (`DIAGNOSTIC`) |
| **Dryer (`TD`)** | DWYW wash load weight | `weight` | `measurement` | `g` | No (`DIAGNOSTIC`) |
| **Dryer (`TD`)** | Load weight (OptiSense) | `weight` | `measurement` | `g` | No (`DIAGNOSTIC`) |
| **Dryer (`TD`)** | Measured load weight | `weight` | `measurement` | `g` | No (`DIAGNOSTIC`) |
| **Dryer (`TD`)** | Nominal load weight | `weight` | `measurement` | `g` | No (`DIAGNOSTIC`) |
| **Dishwasher (`DW`)** | Total cycles | — | `total_increasing` | `cycles` | Yes (`DIAGNOSTIC`) |
| **Dishwasher (`DW`)** | Eco score | — | `measurement` | — | No (`DIAGNOSTIC`) |
| **Dishwasher (`DW`)** | Energy score | — | `measurement` | — | No (`DIAGNOSTIC`) |
| **Dishwasher (`DW`)** | Water score | — | `measurement` | — | No (`DIAGNOSTIC`) |

*(Plus `measurement` LTS on `OV` temperatures, `CR` cavity temperatures, `AP` PM1/PM2.5/PM10/TVOC, and `RVC` battery percentage.)*

## Platform Matrix

### `binary_sensor` (`PARALLEL_UPDATES = 0`)
- **Electrolux Cloud hub:** `API` (`connectivity`, `DIAGNOSTIC`), `Live stream` (`connectivity`, `DIAGNOSTIC`, state-aware `mdi:broadcast` / `mdi:broadcast-off`).
- **All appliances:** `Connection state` (`connectivity`, `DIAGNOSTIC`, always available even when appliance is offline), lean `Alert` (`problem`, `DIAGNOSTIC`, `extra_state_attributes={"active_alerts": [...]}`).
- **Structured Oven (`SO`):** `Door`, `Food probe`, `Water tray` (`plug`), `Preheat complete`, `Cleaning reminder` (`problem`, `DIAGNOSTIC`), `Descaling reminder` (`problem`, `DIAGNOSTIC`).
- **Dryer (`TD`):** `Door`, `UI lock mode` (`lock`, `DIAGNOSTIC`), `Refresh program`, disabled `Remote notification pending` (`DIAGNOSTIC`), disabled `DWYW load overload` & `DWYW wash load error` (`problem`, `DIAGNOSTIC`).
- **Dishwasher (`DW`):** `Door`, `UI lock mode` (`lock`, `DIAGNOSTIC`), `Eco mode`, `Salt missing` (`problem`, `DIAGNOSTIC`), `Rinse aid low` (`problem`, `DIAGNOSTIC`), disabled `Maintenance due` (`problem`, `DIAGNOSTIC`), disabled `Pre-select last program` (`DIAGNOSTIC`).
- **Other appliances (`OV`, `HB`, `HD`, `CR`, `WM`, `WD`):** `Door`, `Food probe`, `UI lock mode` (`lock`), hob pot detection, hood drawer/auto-off/charcoal filter.

### `light` (`PARALLEL_UPDATES = 1`)
- **Oven / Steamer (`SO`, `OV`):** Cavity light (`ColorMode.ONOFF`).
- **Hood (`HD`):** Dimmable & color-temperature hood light (`ColorMode.COLOR_TEMP` / `BRIGHTNESS`).

### `switch` (`PARALLEL_UPDATES = 1`)
- **Structured Oven (`SO`):** `Child lock` (`CONFIG`).
- **Dryer (`TD`):** `Power` (consolidates `ON`/`OFF`), `Eco mode`, `Night mode`, `Quick mode`, `Reverse plus`, `Child lock` (`CONFIG`), `Network always on` (`CONFIG`).
- **Dishwasher (`DW`):** `Auto door opener`, `Extra dry`, `Extra power`, `Extra silent`, `Glass care`, `One rack`, `Sanitize`, `Spray zone`, `Zone clean`, `Key tone` (`CONFIG`).
- **Hob (`HB`):** `Child lock` (`CONFIG`).

### `number` (`PARALLEL_UPDATES = 1`)
- **Structured Oven (`SO`):** `Target temperature` (`°C`/`°F`), `Target food probe temperature` (`°C`/`°F`), `Target duration` (`s`), `Delayed start` (`s`), `Sound volume` (`CONFIG`), disabled `Reminder time` (`s`, `CONFIG`), disabled `Local time offset` (`s`, `CONFIG`).
- **Dryer (`TD`):** `Anti-crease` (`min`), `Timed drying` (`min`, automatically `unavailable` when program-locked), `Delayed start` (`s`), `Finish in` (`s`), disabled `Memory slot` (`CONFIG`).
- **Dishwasher (`DW`):** `Delayed start` (`s`, clamps vendor `-1` sentinel to `0`), `Rinse aid level` (`CONFIG`).
- **Fridge/Freezer (`CR`) & Oven (`OV`):** Cavity target temperature (`°C`/`°F`).

### `select` (`PARALLEL_UPDATES = 1`)
- **Structured Oven (`SO`):** `Program` (standard + all 31 `GUIDED_*` programs with deduplicated aliases), `Fast heat-up` (`CONFIG`), `Display light` (`CONFIG`), `Sound tone` (`CONFIG`), disabled `Clock style`, `Language` (typo-fixed), `Local time automatic mode`, `Temperature unit` (when writable), `Target duration end action`, `Target food probe end action`, naturally sorted `Water hardness` (`CONFIG`).
- **Dryer (`TD`):** `Program` (incl. `COTTON_PR_ECO` & fixed `SHIRTS_PR_BUSINESSSHIRT`), `Dryness level`, `Humidity target`, `Steam level`, `End of cycle sound` (`CONFIG`), disabled `Water hardness` (`CONFIG`).
- **Dishwasher (`DW`):** `Program`, `Display light` (`CONFIG`), `Display on floor` (`CONFIG`), `End of cycle sound` (`CONFIG`), disabled `Water hardness` (`CONFIG`).
- **Other appliances (`WM`, `WD`, `HB`, `HD`, `OV`, `DH`):** Programs, spin speed, wash temperature, hob/hood fan level & state, sound tone (`CONFIG`), dehumidifier fan speed.

### `button` (`PARALLEL_UPDATES = 1`)
- **Operational buttons (zero `ButtonDeviceClass.RESTART`):** `Start`, `Pause`, `Resume`, `Stop`.
- **Disabled-by-default utility buttons:** `Manual sync` (`DIAGNOSTIC`), `Clear cycle personalization` (`TD`, `CONFIG`).

### `sensor` (`PARALLEL_UPDATES = 0`)
- All primary `ENUM` sensors (`appliance_state`, `cycle_phase`, `water_tank_level`, `remote_control` `DIAGNOSTIC`), timers (`start_at`, `end_at`, `running_time`, `time_left`), LTS counters & scores, disabled `DIAGNOSTIC` telemetry (`wifi_signal_quality`, `ota_state`, `process_phase`, `eco_level` mapping `255 → None`, `soil_level`, `language`, read-only `temperature_unit`, `minimum_finish_in`, `dwyw_estimated_drying_time`, `maintenance_1_threshold`).

### `climate`, `fan`, `humidifier`, `vacuum` (`PARALLEL_UPDATES = 1`)
- Full native compound entities for Electrolux ACs, air purifiers, dehumidifiers, and robot vacuums (including room/segment cleaning).
