"""Home Assistant's own test helpers; their package has another name since 2026.12."""

try:
    from pytest_homeassistant.common import MockConfigEntry, MockUser, async_fire_time_changed
except ImportError:
    from pytest_homeassistant_custom_component.common import (
        MockConfigEntry,
        MockUser,
        async_fire_time_changed,
    )

__all__ = ["MockConfigEntry", "MockUser", "async_fire_time_changed"]
