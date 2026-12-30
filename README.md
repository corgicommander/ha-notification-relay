AI disclosure: This project was developed with the assistance of AI tools (Claude Opus 5.6).

<!-- ha-marketplace:exclude-start -->
<img src="images/icon.png" alt="" width="80" align="right">
<!-- ha-marketplace:exclude-end -->

# Notification Grid

Home Assistant integration that adds a Notifications page to the sidebar, where you tick which phone gets which
notifications. Your automations send to a category like Laundry, and the page decides who gets it. New phone? Pick it once
on the page instead of editing every automation.

![The Notifications page on a computer and on a phone](images/screenshots.webp)

> It's brand new and in use on one Home Assistant (2026.12) with one iPhone. Not tested yet: Android phones and more than
> one real phone at once. The code hasn't had an independent review.

## What you get

- **A grid**: a row per kind of notification, a column per person or phone, and a box to tick where they meet.
- **One action** for your automations, **Send to a category**. Buttons, pictures, sounds and critical alerts work the same
  as with the phone's own notify action.
- **A warning when a chosen phone was deleted from Home Assistant**, instead of notifications that quietly go nowhere.
- **Safety alerts**: mark a category like smoke or water leaks, and if none of the chosen phones can be reached, it goes to all.

The grid stays in your Home Assistant. The notifications travel the way they always do with the Home Assistant app, usually
through its push service and Apple or Google.

<!-- ha-marketplace:exclude-start -->
## Install

[![Open Notification Grid in the Home Assistant Marketplace or HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=corgicommander&repository=ha-notification-grid&category=integration)

The button offers to add this as a custom repository in Home Assistant's Marketplace or HACS. Install it there and restart.
Or copy `custom_components/notification_grid` to `config/custom_components/` and restart.
<!-- ha-marketplace:exclude-end -->

## Set up

Needs Home Assistant 2026.10 or newer, and the Home Assistant app on your phone with notifications allowed.

[![Start setting up Notification Grid](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=notification_grid)

1. **Settings → Devices & services → Add integration → Notification Grid**.
2. Open **Notifications** in the sidebar. Press **+** for a column, type a name and choose a phone. **Send test** shows if
   it arrives.
3. Add your categories, and tick who gets what.
4. In your automations, replace "Send a notification to my phone" with **Notification Grid: Send to a category**:

```yaml
action: notification_grid.send
data:
  category: laundry
  title: Washer done
  message: The washing is complete.
```

## Good to know

- It only handles what your automations send through this action. Automations that still notify a phone directly, and
  integrations with their own alerts, aren't affected.
- Anyone who can sign in to your Home Assistant can change the grid, except read-only users.
- Home Assistant can't tell that you got a new phone or removed the app. Pick the new phone on the page, and delete the old one
  under Settings → Devices & services → Mobile App.
- A category that isn't in the grid yet is added by itself the first time something is sent to it.

[Guide](docs/guide.md) · [Changelog](CHANGELOG.md) · [MIT](LICENSE)
