# Use Cases & Automation Examples

## Real-World Use Cases

- **Cycle Completion Notifications:** Get instant mobile or voice notifications when the dryer, dishwasher, washer, or oven finishes a cycle — using clean, locale-independent lowercase `ENUM` states (`running` → `end_of_cycle`).
- **Automated Utility Room Ventilation:** Run a bathroom or laundry room exhaust fan while the tumble dryer is `running`, then keep it running for 30 minutes after transitioning to `idle` or `end_of_cycle`.
- **Proactive Maintenance Alerts:** Group `salt_missing`, `rinse_aid_low`, `cleaning_reminder`, and `descaling_reminder` `binary_sensor`s into a single dashboard alert or notification automation.
- **Voice Assistant Control (Assist):** Ask for oven/steamer temperatures or food probe temperatures, check whether appliance doors are closed, and toggle oven cavity lights natively via the `light` domain.
- **Long-Term Appliance Tracking:** Graph oven cooking temperatures, cumulative dryer runtime hours, and wash/dry cycle counts in Home Assistant Long-Term Statistics.

---

## Example 1: Appliance Finished Notification

```yaml
alias: Appliance Finished Notification
mode: parallel
triggers:
  - id: dryer
    trigger: state
    entity_id: sensor.dryer_appliance_state
    from: "running"
    to: "end_of_cycle"
  - id: dishwasher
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
      title: >-
        {% if trigger.id == 'dryer' %}Dryer finished{% else %}Dishwasher finished{% endif %}
      message: >-
        {% if trigger.id == 'dryer' %}Your dryer cycle is complete.{% else %}Your dishwasher cycle is complete.{% endif %}
```

---

## Example 2: Utility Room Fan Control Based on Dryer State

```yaml
alias: Utility Room Fan with Dryer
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
    to: ["idle", "end_of_cycle"]
    not_from: ["unknown", "unavailable"]
    for:
      minutes: 30
actions:
  - choose:
      - conditions:
          - condition: trigger
            id: started
        sequence:
          - action: switch.turn_on
            target:
              entity_id: switch.utility_room_fan
      - conditions:
          - condition: trigger
            id: finished
        sequence:
          - action: switch.turn_off
            target:
              entity_id: switch.utility_room_fan
```

---

## Example 3: Maintenance Reminder Alert (Salt, Rinse Aid, Oven Cleaning/Descaling)

```yaml
alias: Appliance Maintenance Needed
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
      title: "Appliance maintenance needed"
      message: "{{ trigger.to_state.name }} is active."
```

---

## Example 4: Alert Card for Active Appliance Alarms

```yaml
type: conditional
conditions:
  - condition: state
    entity: binary_sensor.dryer_alert
    state: "on"
card:
  type: markdown
  title: Dryer Alert
  content: >
    Active alerts: {{ state_attr('binary_sensor.dryer_alert', 'active_alerts') | join(', ') }}
```

---

## Example 5: Dashboard Tile with Offline Guard

Because powered-down appliances (such as dishwashers that auto-power-off after a cycle) report `unavailable` on operational entities while `connection_state` reports `off`, guard dashboard alerts against both `unavailable` and `unknown`:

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
