"""Home Assistant with registered phones whose pushes are recorded."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any
from unittest.mock import patch

import pytest

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component

from custom_components.notification_relay.const import DOMAIN
from custom_components.notification_relay.grid import Grid

from .common import MockConfigEntry


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Let Home Assistant load the integration."""


class Phones:
    """Registers phones, and remembers what was pushed to them."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.pushed: list[tuple[str, dict[str, Any]]] = []
        self.entries: dict[str, MockConfigEntry] = {}
        self.broken: set[str] = set()

    async def add(
        self, name: str, maker: str = "Apple", model: str = "iPhone19,4", number: int = 1
    ) -> str:
        """Register a phone; returns its device id."""
        entry = MockConfigEntry(
            domain="mobile_app",
            title=name,
            data={
                "app_data": {"push_token": name, "push_url": "https://push.invalid"},
                "app_id": "io.robbie.HomeAssistant",
                "app_name": "Home Assistant",
                "app_version": "2026.12",
                "device_id": f"id-{name}-{number}",
                "device_name": name,
                "manufacturer": maker,
                "model": model,
                "os_name": "iOS",
                "os_version": "27",
                "supports_encryption": False,
                "user_id": "someone",
                "webhook_id": f"hook-{name}-{number}",
            },
        )
        entry.add_to_hass(self.hass)
        assert await self.hass.config_entries.async_setup(entry.entry_id)
        await self.hass.async_block_till_done()
        self.entries[name] = entry
        registry = dr.async_get(self.hass)
        return dr.async_entries_for_config_entry(registry, entry.entry_id)[0].id

    async def remove(self, name: str) -> None:
        """The phone was deleted in Home Assistant."""
        await self.hass.config_entries.async_remove(self.entries.pop(name).entry_id)
        await self.hass.async_block_till_done()

    async def push(self, _session: Any, *args: Any) -> None:
        """Stands in for the push server."""
        # 2026.10 passes the entry, 2026.12 the name.
        name = args[0] if isinstance(args[0], str) else args[0].title
        if name in self.broken:
            raise RuntimeError("no connection")
        self.pushed.append((name, args[-1]))

    @property
    def names(self) -> list[str]:
        """Who got something, in alphabetical order."""
        return sorted(name for name, _ in self.pushed)


@pytest.fixture
async def phones(hass: HomeAssistant) -> Any:
    """The phones."""
    fake = Phones(hass)
    with patch("homeassistant.components.mobile_app.notify._send_message", fake.push):
        assert await async_setup_component(hass, "homeassistant", {})
        assert await async_setup_component(hass, "mobile_app", {})
        await hass.async_block_till_done()
        yield fake


@pytest.fixture
def entry(hass: HomeAssistant) -> MockConfigEntry:
    """The integration, not yet set up."""
    entry = MockConfigEntry(domain=DOMAIN, title="Notification Relay", data={})
    entry.add_to_hass(hass)
    return entry


@pytest.fixture
def start(hass: HomeAssistant, entry: MockConfigEntry) -> Callable[[], Awaitable[Grid]]:
    """Sets the integration up."""

    async def run() -> Grid:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        return hass.data[DOMAIN]

    return run
