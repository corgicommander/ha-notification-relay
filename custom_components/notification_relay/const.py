"""Constants for Notification Relay."""

from __future__ import annotations

DOMAIN = "notification_relay"
NAME = "Notification Relay"

PANEL_PATH = "notification-relay"
PANEL_TITLE = "Notifications"
PANEL_ICON = "mdi:cellphone-message"

STORAGE_KEY = DOMAIN
STORAGE_VERSION = 1

SIGNAL_CHANGED = f"{DOMAIN}_changed"
ISSUE_PHONE_MISSING = "phone_missing"

SERVICE_SEND = "send"

DEFAULT_ICON = "mdi:bell-outline"

# Takes a notification off the phone again, instead of showing one.
CLEAR_NOTIFICATION = "clear_notification"
