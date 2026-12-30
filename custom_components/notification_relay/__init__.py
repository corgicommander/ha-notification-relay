"""Notification Relay: automations send to a category, a page in the sidebar decides
which phones get it."""

from __future__ import annotations

import logging
from pathlib import Path

import voluptuous as vol

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.mobile_app.const import DOMAIN as MOBILE_APP
from homeassistant.config_entries import (
    SIGNAL_CONFIG_ENTRY_CHANGED,
    ConfigEntry,
    ConfigEntryChange,
)
from homeassistant.const import Platform
from homeassistant.core import (
    Event,
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import (
    config_validation as cv,
    device_registry as dr,
    issue_registry as ir,
)
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.service import async_set_service_schema
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from . import websocket
from .const import (
    DOMAIN,
    ISSUE_PHONE_MISSING,
    PANEL_ICON,
    PANEL_PATH,
    PANEL_TITLE,
    SERVICE_SEND,
    SIGNAL_CHANGED,
)
from .grid import Grid

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.BINARY_SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
FILES_URL = f"/{DOMAIN}_files"

SEND_SCHEMA = vol.Schema(
    {
        vol.Required("category"): vol.All(cv.string, vol.Length(min=1)),
        vol.Required("message"): cv.string,
        vol.Optional("title"): cv.string,
        vol.Optional("data"): dict,
    }
)


def _running(hass: HomeAssistant) -> Grid:
    if (grid := hass.data.get(DOMAIN)) is None:
        raise ServiceValidationError("Notification Relay isn't running")
    return grid


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the actions, the page's commands and its files."""

    async def send(call: ServiceCall) -> ServiceResponse:
        sent = await _running(hass).async_send(
            call.data["category"],
            call.data["message"],
            call.data.get("title"),
            call.data.get("data"),
            call.context,
        )
        return {"sent_to": sent} if call.return_response else None

    hass.services.async_register(
        DOMAIN, SERVICE_SEND, send, SEND_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    websocket.async_register(hass)
    await hass.http.async_register_static_paths(
        [StaticPathConfig(FILES_URL, str(Path(__file__).parent / "www"), cache_headers=False)]
    )
    return True


@callback
def _async_describe_send(hass: HomeAssistant, grid: Grid) -> None:
    """Offer the categories by name in the automation editor."""
    options = [{"value": item.id, "label": item.name} for item in grid.categories]
    async_set_service_schema(
        hass,
        DOMAIN,
        SERVICE_SEND,
        {
            "fields": {
                "category": {
                    "required": True,
                    "selector": {"select": {"options": options, "custom_value": True}},
                },
                "title": {"selector": {"text": {}}},
                "message": {"required": True, "selector": {"text": {"multiline": True}}},
                "data": {"selector": {"object": {}}},
            },
        },
    )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Load the grid and show the page."""
    grid = Grid(hass)
    await grid.async_load()
    hass.data[DOMAIN] = grid

    entry.async_on_unload(
        async_dispatcher_connect(
            hass, SIGNAL_CHANGED, callback(lambda: _async_describe_send(hass, grid))
        )
    )
    _async_describe_send(hass, grid)
    _async_follow_phones(hass, entry, grid)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    integration = await async_get_integration(hass, DOMAIN)
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_PATH,
        webcomponent_name="notification-relay-panel",
        module_url=f"{FILES_URL}/panel.js?v={integration.version}",
        sidebar_title=PANEL_TITLE,
        sidebar_icon=PANEL_ICON,
        require_admin=False,
        handle_safe_area=True,
    )
    entry.async_on_unload(callback(lambda: frontend.async_remove_panel(hass, PANEL_PATH)))
    return True


@callback
def _async_follow_phones(hass: HomeAssistant, entry: ConfigEntry, grid: Grid) -> None:
    """Notice phones that come, go or get another name."""
    # A phone registers in several steps: look when they are done.
    debouncer = Debouncer(
        hass,
        _LOGGER,
        cooldown=2,
        immediate=False,
        function=grid.async_refresh,
    )
    entry.async_on_unload(debouncer.async_shutdown)

    @callback
    def entry_changed(_change: ConfigEntryChange, changed: ConfigEntry) -> None:
        if changed.domain == MOBILE_APP:
            debouncer.async_schedule_call()

    @callback
    def device_changed(event: Event[dr.EventDeviceRegistryUpdatedData]) -> None:
        debouncer.async_schedule_call()

    @callback
    def started(_hass: HomeAssistant) -> None:
        grid.started = True
        grid.async_refresh()

    entry.async_on_unload(
        async_dispatcher_connect(hass, SIGNAL_CONFIG_ENTRY_CHANGED, entry_changed)
    )
    entry.async_on_unload(hass.bus.async_listen(dr.EVENT_DEVICE_REGISTRY_UPDATED, device_changed))
    entry.async_on_unload(async_at_started(hass, started))


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Save, and take the page away."""
    if unloaded := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        grid: Grid = hass.data.pop(DOMAIN)
        await grid.async_save_now()
        ir.async_delete_issue(hass, DOMAIN, ISSUE_PHONE_MISSING)
    return unloaded
