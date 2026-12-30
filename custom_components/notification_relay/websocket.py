"""What the page asks for and changes."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

import voluptuous as vol

from homeassistant.auth.const import GROUP_ID_ADMIN, GROUP_ID_USER
from homeassistant.auth.models import User
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, Unauthorized
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import DOMAIN, SIGNAL_CHANGED
from .grid import Grid
from .phones import async_phones

NAME = vol.All(str, vol.Length(max=60))
CATEGORY_DETAILS = {
    vol.Optional("icon"): cv.icon,
    vol.Optional("description"): vol.All(str, vol.Length(max=200)),
    vol.Optional("critical"): bool,
}
DETAILS = ("icon", "description", "critical")


def _grid(hass: HomeAssistant) -> Grid:
    if (grid := hass.data.get(DOMAIN)) is None:
        raise HomeAssistantError("Notification Relay isn't running")
    return grid


def may_edit(user: User) -> bool:
    """Everybody who lives here, but no read-only account."""
    return user.is_admin or any(
        group.id in (GROUP_ID_ADMIN, GROUP_ID_USER) for group in user.groups
    )


def _editable(hass: HomeAssistant, connection: websocket_api.ActiveConnection) -> Grid:
    if not may_edit(connection.user):
        raise Unauthorized
    return _grid(hass)


@callback
def page_state(hass: HomeAssistant, user: User) -> dict[str, Any]:
    """Everything the page shows."""
    grid = _grid(hass)
    phones = async_phones(hass)
    return {
        "can_edit": may_edit(user),
        "categories": [asdict(category) for category in grid.categories],
        "columns": [
            {
                **asdict(column),
                "missing": bool(
                    grid.started and column.device_id and column.device_id not in phones
                ),
            }
            for column in grid.columns
        ],
        "phones": [asdict(phone) for phone in phones.values()],
    }


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/subscribe"})
@callback
def ws_subscribe(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Send the grid now and after every change."""

    @callback
    def send() -> None:
        # While the integration reloads there is nothing to show.
        if DOMAIN in hass.data:
            connection.send_event(msg["id"], page_state(hass, connection.user))

    _grid(hass)
    connection.subscriptions[msg["id"]] = async_dispatcher_connect(hass, SIGNAL_CHANGED, send)
    connection.send_result(msg["id"])
    send()


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/column/add",
        vol.Optional("name", default=""): NAME,
        vol.Optional("device_id"): vol.Any(str, None),
        vol.Optional("categories"): [str],
        vol.Optional("position"): vol.All(int, vol.Range(min=0)),
    }
)
@callback
def ws_add_column(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Add a column, or put a removed one back."""
    column = _editable(hass, connection).async_add_column(
        msg["name"], msg.get("device_id"), msg.get("categories"), msg.get("position")
    )
    connection.send_result(msg["id"], {"column_id": column.id})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/column/update",
        vol.Required("column_id"): str,
        vol.Optional("name"): NAME,
        vol.Optional("device_id"): vol.Any(str, None),
        vol.Optional("categories"): {str: bool},
    }
)
@callback
def ws_update_column(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Change the name, the phone or the ticks of a column."""
    changes = {key: msg[key] for key in ("name", "device_id", "categories") if key in msg}
    _editable(hass, connection).async_update_column(msg["column_id"], **changes)
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/column/remove", vol.Required("column_id"): str}
)
@callback
def ws_remove_column(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Remove a column."""
    _editable(hass, connection).async_remove_column(msg["column_id"])
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/column/test", vol.Required("column_id"): str}
)
@websocket_api.async_response
async def ws_test_column(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Send a test to the phone of a column."""
    await _editable(hass, connection).async_test(msg["column_id"])
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/category/add", vol.Required("name"): NAME, **CATEGORY_DETAILS}
)
@callback
def ws_add_category(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Add a category."""
    details = {key: msg[key] for key in DETAILS if key in msg}
    category = _editable(hass, connection).async_add_category(msg["name"], **details)
    connection.send_result(msg["id"], {"category_id": category.id})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/category/update",
        vol.Required("category_id"): str,
        vol.Optional("name"): NAME,
        vol.Optional("position"): vol.All(int, vol.Range(min=0)),
        **CATEGORY_DETAILS,
    }
)
@callback
def ws_update_category(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Change a category, or move it up or down."""
    changes = {key: msg[key] for key in ("name", "position", *DETAILS) if key in msg}
    _editable(hass, connection).async_update_category(msg["category_id"], **changes)
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/category/remove", vol.Required("category_id"): str}
)
@callback
def ws_remove_category(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Remove a category."""
    _editable(hass, connection).async_remove_category(msg["category_id"])
    connection.send_result(msg["id"])


@callback
def async_register(hass: HomeAssistant) -> None:
    """Register the commands."""
    for command in (
        ws_subscribe,
        ws_add_column,
        ws_update_column,
        ws_remove_column,
        ws_test_column,
        ws_add_category,
        ws_update_category,
        ws_remove_category,
    ):
        websocket_api.async_register_command(hass, command)
