"""Constants for Notification Grid."""

from __future__ import annotations

DOMAIN = "notification_grid"
NAME = "Notification Grid"

PANEL_PATH = "notification-grid"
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
