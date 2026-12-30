"""The grid: which phone gets which category, and sending accordingly."""

from __future__ import annotations

import asyncio
from collections.abc import Iterable
from copy import deepcopy
from dataclasses import asdict, dataclass, field, fields
import logging
from typing import Any
from uuid import uuid4

from homeassistant.core import Context, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import Store
from homeassistant.util import slugify

from .const import (
    CLEAR_NOTIFICATION,
    DEFAULT_ICON,
    DOMAIN,
    ISSUE_PHONE_MISSING,
    SIGNAL_CHANGED,
    STORAGE_KEY,
    STORAGE_VERSION,
)
from .phones import async_phones, async_push

_LOGGER = logging.getLogger(__name__)

SAVE_DELAY = 1


@dataclass(slots=True)
class Category:
    """A row: one kind of notification."""

    id: str
    name: str
    icon: str = DEFAULT_ICON
    description: str = ""
    # Safety alerts: never lost because a phone was replaced.
    critical: bool = False


@dataclass(slots=True)
class Column:
    """A column: a person, their phone, and the ids of the categories it gets."""

    id: str
    name: str = ""
    device_id: str | None = None
    # As last seen, to say which phone it was once it is gone.
    phone_name: str = ""
    categories: list[str] = field(default_factory=list)


def _load[T: (Category, Column)](cls: type[T], stored: dict[str, Any]) -> T:
    """Read a row or column, also one written by a newer or older version."""
    known = {item.name for item in fields(cls)}
    return cls(**{key: value for key, value in stored.items() if key in known})


class Grid:
    """What the page shows and changes."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.columns: list[Column] = []
        self.categories: list[Category] = []
        # Phones register one by one while Home Assistant starts: none is missing yet.
        self.started = False
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)

    async def async_load(self) -> None:
        """Read the grid from disk."""
        stored = await self._store.async_load() or {}
        self.categories = [_load(Category, item) for item in stored.get("categories", [])]
        self.columns = [_load(Column, item) for item in stored.get("columns", [])]

    async def async_save_now(self) -> None:
        """Write the grid to disk without waiting."""
        await self._store.async_save(self._data())

    def _data(self) -> dict[str, Any]:
        return {
            "categories": [asdict(category) for category in self.categories],
            "columns": [asdict(column) for column in self.columns],
        }

    @callback
    def async_changed(self) -> None:
        """Save, and tell everybody who shows the grid."""
        self._store.async_delay_save(self._data, SAVE_DELAY)
        self.async_refresh()

    @callback
    def async_refresh(self) -> None:
        """Phones came, went or were renamed, or the grid was changed."""
        phones = async_phones(self.hass)
        for column in self.columns:
            phone = phones.get(column.device_id or "")
            if phone and phone.name != column.phone_name:
                column.phone_name = phone.name
                self._store.async_delay_save(self._data, SAVE_DELAY)
        self._async_check_phones()
        async_dispatcher_send(self.hass, SIGNAL_CHANGED)

    # ------------------------------------------------------------------ rows

    def find_category(self, text: str) -> Category | None:
        """A category by its id or its name."""
        wanted = slugify(text)
        by_id = {category.id: category for category in self.categories}
        return by_id.get(wanted) or next(
            (category for category in self.categories if slugify(category.name) == wanted), None
        )

    def _check_name(self, name: str, own: Category | None = None) -> None:
        for category in self.categories:
            if category is not own and slugify(category.name) == slugify(name):
                raise HomeAssistantError(f"There already is a category {category.name}")

    def category(self, category_id: str) -> Category:
        """A category by its id."""
        for category in self.categories:
            if category.id == category_id:
                return category
        raise HomeAssistantError("This category no longer exists")

    @callback
    def async_add_category(self, name: str, **details: Any) -> Category:
        """Add a category.

        The first column gets it, so that nothing is lost until somebody has
        decided who wants it.
        """
        name = name.strip()
        if not (category_id := slugify(name)) or not name:
            raise HomeAssistantError("A category needs a name")
        self._check_name(name)
        # The id may still belong to one that got another name.
        taken, number = {item.id for item in self.categories}, 2
        while category_id in taken:
            category_id, number = f"{slugify(name)}_{number}", number + 1
        category = Category(category_id, name, **details)
        self.categories.append(category)
        if self.columns:
            self.columns[0].categories.append(category.id)
        self.async_changed()
        return category

    @callback
    def async_update_category(
        self, category_id: str, *, position: int | None = None, **changes: Any
    ) -> None:
        """Change a category. Its id stays, so that automations keep working."""
        category = self.category(category_id)
        if "name" in changes:
            changes["name"] = changes["name"].strip()
            if not slugify(changes["name"]):
                raise HomeAssistantError("A category needs a name")
            self._check_name(changes["name"], category)
        for key, value in changes.items():
            setattr(category, key, value)
        if position is not None:
            self.categories.remove(category)
            self.categories.insert(position, category)
        self.async_changed()

    @callback
    def async_remove_category(self, category_id: str) -> None:
        """Remove a category."""
        category = self.category(category_id)
        self.categories.remove(category)
        for column in self.columns:
            if category.id in column.categories:
                column.categories.remove(category.id)
        self.async_changed()

    # --------------------------------------------------------------- columns

    def column(self, column_id: str) -> Column:
        """A column by its id."""
        for column in self.columns:
            if column.id == column_id:
                return column
        raise HomeAssistantError("This column no longer exists")

    @callback
    def async_add_column(
        self,
        name: str = "",
        device_id: str | None = None,
        categories: Iterable[str] | None = None,
        position: int | None = None,
    ) -> Column:
        """Add a column. Safety alerts are on until somebody turns them off.

        The first one starts with everything, because nobody else gets it.
        """
        known = {category.id: category for category in self.categories}
        if categories is None:
            categories = [
                key for key, category in known.items() if category.critical or not self.columns
            ]
        column = Column(
            uuid4().hex,
            name.strip(),
            categories=[key for key in dict.fromkeys(categories) if key in known],
        )
        if device_id:
            self._choose_phone(column, device_id)
        self.columns.insert(len(self.columns) if position is None else position, column)
        self.async_changed()
        return column

    def _choose_phone(self, column: Column, device_id: str | None) -> None:
        phone = async_phones(self.hass).get(device_id or "")
        if device_id and phone is None:
            raise HomeAssistantError("Home Assistant can't reach this phone")
        column.device_id = device_id or None
        column.phone_name = phone.name if phone else ""

    @callback
    def async_update_column(
        self,
        column_id: str,
        *,
        name: str | None = None,
        categories: dict[str, bool] | None = None,
        **phone: str | None,
    ) -> None:
        """Change what is given; `categories` says which ones go on or off."""
        column = self.column(column_id)
        if "device_id" in phone:
            self._choose_phone(column, phone["device_id"])
        if name is not None:
            column.name = name.strip()
        for category_id, wanted in (categories or {}).items():
            self.category(category_id)
            if wanted and category_id not in column.categories:
                column.categories.append(category_id)
            elif not wanted and category_id in column.categories:
                column.categories.remove(category_id)
        self.async_changed()

    @callback
    def async_remove_column(self, column_id: str) -> None:
        """Remove a column."""
        self.columns.remove(self.column(column_id))
        self.async_changed()

    # ---------------------------------------------------------------- phones

    def chosen_phones(self, category_id: str) -> list[str]:
        """Device ids of the phones that get a category, each once."""
        return list(
            dict.fromkeys(
                column.device_id
                for column in self.columns
                if column.device_id and category_id in column.categories
            )
        )

    def problems(self) -> list[str]:
        """What keeps notifications from arriving, in words."""
        if not self.started:
            return []
        phones = async_phones(self.hass)
        found = [
            f"{column.name or 'Unnamed'}: {column.phone_name or 'the phone'} is no longer connected"
            for column in self.columns
            if column.device_id and column.device_id not in phones
        ]
        found += [
            f"Nobody gets {category.name}"
            for category in self.categories
            if category.critical and not phones.keys() & set(self.chosen_phones(category.id))
        ]
        return found

    @callback
    def _async_check_phones(self) -> None:
        if not self.started:
            return
        phones = async_phones(self.hass)
        gone = [
            f"{column.name or 'Unnamed'} ({column.phone_name or 'unknown phone'})"
            for column in self.columns
            if column.device_id and column.device_id not in phones
        ]
        if not gone:
            ir.async_delete_issue(self.hass, DOMAIN, ISSUE_PHONE_MISSING)
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            ISSUE_PHONE_MISSING,
            is_fixable=False,
            severity=ir.IssueSeverity.ERROR,
            translation_key=ISSUE_PHONE_MISSING,
            translation_placeholders={"columns": ", ".join(gone)},
        )

    # --------------------------------------------------------------- sending

    async def async_send(
        self,
        text: str,
        message: str,
        title: str | None = None,
        data: dict[str, Any] | None = None,
        context: Context | None = None,
    ) -> list[str]:
        """Send to every phone that gets the category; return their names."""
        category = self.find_category(text)
        if category is None:
            _LOGGER.warning("New notification category: %s", text)
            category = self.async_add_category(text)
        payload: dict[str, Any] = {"message": message}
        if title:
            payload["title"] = title
        if data:
            payload["data"] = data
        if message == CLEAR_NOTIFICATION:
            # Also from phones that no longer get the category: it may still be there.
            everybody = dict.fromkeys(c.device_id for c in self.columns if c.device_id)
            return await self._async_deliver(list(everybody), payload, context)

        chosen = self.chosen_phones(category.id)
        sent = await self._async_deliver(chosen, payload, context)
        if sent or not self._must_arrive(category):
            return sent
        # Rather too many phones than nobody.
        others = {key: one for key, one in async_phones(self.hass).items() if key not in chosen}
        others = {key: one for key, one in others.items() if one.is_phone} or others
        if others:
            _LOGGER.error("%s: reached none of the chosen phones, sending to all", category.name)
            sent = await self._async_deliver(list(others), payload, context)
        if not sent:
            raise HomeAssistantError(f"{category.name}: no phone could be reached")
        return sent

    def _must_arrive(self, category: Category) -> bool:
        """Whether to send to all phones when no chosen one could be reached.

        Not when everybody turned a safety alert off on purpose.
        """
        if not any(column.device_id for column in self.columns):
            return category.critical or not self.columns
        return category.critical and any(
            category.id in column.categories for column in self.columns
        )

    async def async_test(self, column_id: str) -> None:
        """Send a test to the phone of one column."""
        column = self.column(column_id)
        if not column.device_id:
            raise HomeAssistantError("Choose a phone first")
        whose = f"for {column.name} " if column.name else ""
        sent = await self._async_deliver(
            [column.device_id],
            {
                "title": "Test from Home Assistant",
                "message": f"Notifications {whose}arrive on this phone.",
            },
        )
        if not sent:
            raise HomeAssistantError("Home Assistant can't reach this phone")

    async def _async_deliver(
        self, device_ids: list[str], payload: dict[str, Any], context: Context | None = None
    ) -> list[str]:
        """Send to all at once; one that fails must not stop the others.

        Returns the names of those it was handed over for.
        """
        phones = async_phones(self.hass)
        for device_id in device_ids:
            if device_id not in phones:
                _LOGGER.warning("A chosen phone is no longer connected to Home Assistant")
        reachable = [device_id for device_id in device_ids if device_id in phones]
        results = await asyncio.gather(
            *(async_push(self.hass, key, deepcopy(payload), context) for key in reachable),
            return_exceptions=True,
        )
        sent = []
        for device_id, result in zip(reachable, results, strict=True):
            if isinstance(result, Exception):
                _LOGGER.error(
                    "Unable to send a notification to %s: %s", phones[device_id].name, result
                )
            elif isinstance(result, BaseException):
                raise result
            else:
                sent.append(phones[device_id].name)
        return sent
