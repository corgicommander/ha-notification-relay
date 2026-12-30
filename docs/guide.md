# Notification Relay: guide

## The action

`notification_relay.send` takes:

| Field | |
|---|---|
| `category` | The category's id, or its name. The id is shown when you click a category on the page, and stays the same when you rename it. |
| `message` | The text. |
| `title` | The bold first line. Optional. |
| `data` | Extras, the same as for the phone's own notify action: [buttons](https://companion.home-assistant.io/docs/notifications/actionable-notifications), [pictures](https://companion.home-assistant.io/docs/notifications/notification-attachments), [critical alerts](https://companion.home-assistant.io/docs/notifications/critical-notifications), `tag`, `group`, `url`. Optional. |

It can return `sent_to`, the names of the phones it was sent to. That means Home Assistant handed it over, not that the
phone showed it.

A phone that is chosen in two columns gets each notification once.

## Taking a notification away again

Send `clear_notification` as the message, with the same `tag`. It goes to every phone in the grid, also those that don't have
the category ticked, because it may still be on the screen of a phone that was unticked meanwhile.

```yaml
action: notification_relay.send
data:
  category: garage_doors
  message: clear_notification
  data:
    tag: garage-open
```

## New categories

Add them on the page with **+ Category**. If an automation sends to one that doesn't exist, it's added and ticked for the first
column, so the notification still arrives somewhere once that column has a phone. While the grid has no columns at all, everything goes
to all phones. Categories you add on the page start ticked for the first column too.

## Safety alerts

Click a category and turn on **Safety alert** for things like smoke, carbon monoxide or water leaks. Then:

- It's ticked for every new column.
- The page warns when nobody gets it.
- If it can't be handed over to any of the chosen phones, for example because they were deleted from Home Assistant, it goes to
  all phones. If you untick it for everyone yourself, nobody gets it.
- That doesn't cover a phone you wiped, replaced or removed the app from: see [below](#when-a-phone-is-gone).

Please don't make Home Assistant your only smoke alarm.

If you'd like a safety alert to arrive even when this integration itself isn't running, for example after a broken update, check
its sensor in the automation. Replace `mobile_app_your_phone` with your phone's own action, and try it once with the
integration turned off:

```yaml
- if: "{{ states('binary_sensor.notification_relay_problem') in ['unavailable', 'unknown'] }}"
  then:
    - action: notify.mobile_app_your_phone
      data:
        title: Water leak
        message: Water in the basement.
  else:
    - action: notification_relay.send
      data:
        category: safety
        title: Water leak
        message: Water in the basement.
```

## When a phone is gone

Home Assistant doesn't notice that you replaced a phone, wiped it or removed the app from it. It keeps sending to the old one. So
when you get a new phone:

1. Sign in with the Home Assistant app on the new phone.
2. Choose it in your column on the Notifications page, and press **Send test**. The ticks stay as they are.
3. Delete the old phone under **Settings → Devices & services → Mobile App**.

If you delete a phone that is still chosen, the page says **No longer connected**, Home Assistant shows a repair notice, and
`binary_sensor.notification_relay_problem` turns on.

## Removing it

Change your automations back first. Then delete the integration in **Settings → Devices & services**. The grid stays in
`.storage/notification_relay` and is back when you add the integration again.
