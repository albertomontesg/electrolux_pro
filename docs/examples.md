# Automation & Dashboard Examples

All state-based sensors use normalized lowercase `snake_case` `SensorDeviceClass.ENUM` values (`off`, `idle`, `ready_to_start`, `running`, `paused`, `delayed_start`, `end_of_cycle`, `alarm`), so automations stay clean and locale-independent.

## 1. Appliance Finished Notifications

```yaml
alias: Appliance Finished Notifications
mode: parallel
triggers:
  - id: dryer_done
    trigger: state
    entity_id: sensor.dryer_appliance_state
    from: "running"
    to: "end_of_cycle"
  - id: dishwasher_done
    trigger: state
    entity_id: sensor.dishwasher_appliance_state
    from: "running"
    to: "end_of_cycle"
  - id: dishwasher_auto_off
    trigger: state
    entity_id: sensor.dishwasher_appliance_state
    from: "running"
    to: "unavailable"
    for:
      minutes: 5
actions:
  - action: notify.mobile_app_phone
    data:
      title: "Appliance Finished"
      message: >-
        {% if trigger.id == 'dryer_done' %}
          The tumble dryer has finished its cycle.
        {% else %}
          The dishwasher has finished its cycle.
        {% endif %}
```

## 2. Dryer Ventilation Fan Control

```yaml
alias: Utility Room Dryer Ventilation
mode: restart
triggers:
  - id: started
    trigger: state
    entity_id: sensor.dryer_appliance_state
    to: "running"
    not_from: ["unknown", "unavailable"]
  - id: finished
    trigger: state
    entity_id: sensor.dryer_appliance_state
    to: ["idle", "end_of_cycle", "off"]
    not_from: ["unknown", "unavailable"]
    for:
      minutes: 30
actions:
  - choose:
      - conditions:
          - condition: trigger
            id: started
        sequence:
          - action: fan.turn_on
            target:
              entity_id: fan.utility_exhaust
      - conditions:
          - condition: trigger
            id: finished
        sequence:
          - action: fan.turn_off
            target:
              entity_id: fan.utility_exhaust
```

## 3. Appliance Maintenance Reminders

Combine `binary_sensor.dishwasher_salt_missing`, `binary_sensor.dishwasher_rinse_aid_low`, `binary_sensor.oven_cleaning_reminder`, `binary_sensor.oven_descaling_reminder`, `binary_sensor.steamer_cleaning_reminder`, and `binary_sensor.steamer_descaling_reminder` into a Binary Sensor Group (`binary_sensor.appliance_maintenance_needed`), or label them `appliance_maintenance`:

```yaml
alias: Appliance Maintenance Reminders
triggers:
  - trigger: state
    entity_id:
      - binary_sensor.dishwasher_salt_missing
      - binary_sensor.dishwasher_rinse_aid_low
      - binary_sensor.oven_cleaning_reminder
      - binary_sensor.oven_descaling_reminder
      - binary_sensor.steamer_cleaning_reminder
      - binary_sensor.steamer_descaling_reminder
    from: "off"
    to: "on"
actions:
  - action: notify.mobile_app_phone
    data:
      title: "Appliance Maintenance Needed"
      message: "{{ trigger.to_state.name }} needs attention."
```

## 4. Dashboard Tile with Offline Guard

```yaml
type: tile
entity: binary_sensor.dishwasher_salt_missing
name: Dishwasher Salt
visibility:
  - condition: state
    entity: binary_sensor.dishwasher_salt_missing
    state_not: "unavailable"
  - condition: state
    entity: binary_sensor.dishwasher_salt_missing
    state_not: "unknown"
```
