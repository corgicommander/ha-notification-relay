"""Tells whether notifications can arrive; automations fall back when it is unavailable."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN, NAME, SIGNAL_CHANGED
from .grid import Grid


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the sensor."""
    async_add_entities([ProblemSensor(entry, hass.data[DOMAIN])])


class ProblemSensor(BinarySensorEntity):
    """On when a chosen phone is gone, or nobody gets the safety alerts."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, entry: ConfigEntry, grid: Grid) -> None:
        self._grid = grid
        # The same in every language, because automations check it.
        self.entity_id = "binary_sensor.notification_relay_problem"
        self._attr_unique_id = f"{entry.entry_id}_problem"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name=NAME, entry_type=DeviceEntryType.SERVICE
        )

    async def async_added_to_hass(self) -> None:
        """Follow the grid."""
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_CHANGED, self.async_write_ha_state)
        )

    @property
    def is_on(self) -> bool:
        """Whether something is wrong."""
        return bool(self._grid.problems())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """What is wrong."""
        return {"problems": self._grid.problems()}
