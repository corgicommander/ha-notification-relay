"""Who gets what, what happens when a phone is gone, and the page's commands."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest

from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.service import async_get_all_descriptions
from homeassistant.util import dt as dt_util

from custom_components.notification_relay.const import DOMAIN

from .common import MockConfigEntry, MockUser, async_fire_time_changed

SENSOR = "binary_sensor.notification_relay_problem"


async def send(hass: HomeAssistant, category: str, **data: Any) -> list[str]:
    """Send as an automation does; returns who got it."""
    answer = await hass.services.async_call(
        DOMAIN,
        "send",
        {"category": category, "message": "Hello", **data},
        blocking=True,
        return_response=True,
    )
    return answer["sent_to"]


async def later(hass: HomeAssistant, seconds: float) -> None:
    """Let time pass."""
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=seconds))
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_flow(hass: HomeAssistant, phones: Any) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert "notification-relay" in hass.data["frontend_panels"]


async def test_only_ticked_phones_get_it(hass: HomeAssistant, phones: Any, start: Any) -> None:
    sam, kim = await phones.add("Sam"), await phones.add("Kim")
    grid = await start()
    grid.async_add_column("Sam", sam)
    second = grid.async_add_column("Kim", kim)
    grid.async_add_category("Laundry")
    grid.async_add_category("Vacuums")
    grid.async_update_column(second.id, categories={"laundry": True})

    assert sorted(await send(hass, "laundry", title="Done", data={"tag": "x"})) == ["Kim", "Sam"]
    assert dict(phones.pushed)["Kim"] == {
        "message": "Hello",
        "title": "Done",
        "data": {"tag": "x"},
    }
    phones.pushed.clear()
    assert await send(hass, "Vacuums") == ["Sam"]  # By name works as well.
    assert "title" not in phones.pushed[0][1]
    grid.async_update_column(grid.columns[0].id, categories={"vacuums": False})
    assert await send(hass, "vacuums") == []


async def test_same_phone_twice_gets_one(hass: HomeAssistant, phones: Any, start: Any) -> None:
    sam = await phones.add("Sam")
    grid = await start()
    grid.async_add_category("Laundry")
    for name in ("Sam", "Again"):
        grid.async_add_column(name, sam, ["laundry"])
    assert await send(hass, "laundry") == ["Sam"]
    assert len(phones.pushed) == 1


async def test_unknown_category_is_added_not_lost(
    hass: HomeAssistant, phones: Any, start: Any
) -> None:
    sam, kim = await phones.add("Sam"), await phones.add("Kim")
    grid = await start()
    grid.async_add_column("Sam", sam)
    grid.async_add_column("Kim", kim)
    assert await send(hass, "Mail box") == ["Sam"]
    assert [(item.id, item.name) for item in grid.categories] == [("mail_box", "Mail box")]
    grid.async_update_category("mail_box", name="Post")
    assert await send(hass, "mail_box") == ["Sam"]
    assert len(grid.categories) == 1


async def test_clearing_reaches_unticked_phones(
    hass: HomeAssistant, phones: Any, start: Any
) -> None:
    sam = await phones.add("Sam")
    grid = await start()
    grid.async_add_category("Garage")
    grid.async_add_column("Sam", sam, [])
    assert await send(hass, "garage") == []
    assert await send(hass, "garage", message="clear_notification", data={"tag": "x"}) == ["Sam"]


async def test_safety_reaches_somebody(hass: HomeAssistant, phones: Any, start: Any) -> None:
    old = await phones.add("Old")
    await phones.add("New")
    await phones.add("Car", "Polestar", "Aptiv")
    grid = await start()
    grid.async_add_category("Safety", critical=True)
    assert await send(hass, "safety") == ["New", "Old"]  # No column at all yet.
    column = grid.async_add_column("Sam", old)
    assert column.categories == ["safety"]
    assert await send(hass, "safety") == ["Old"]
    await phones.remove("Old")
    assert await send(hass, "safety") == ["New"]
    # Turned off on purpose: that is respected.
    grid.async_update_column(column.id, categories={"safety": False})
    assert await send(hass, "safety") == []


async def test_one_failing_phone(hass: HomeAssistant, phones: Any, start: Any) -> None:
    sam, kim = await phones.add("Sam"), await phones.add("Kim")
    grid = await start()
    grid.async_add_category("Laundry")
    grid.async_add_column("Sam", sam, ["laundry"])
    grid.async_add_column("Kim", kim, ["laundry"])
    phones.broken = {"Sam"}
    assert await send(hass, "laundry") == ["Kim"]
    phones.broken = {"Sam", "Kim"}
    assert await send(hass, "laundry") == []


async def test_safety_goes_on_after_a_failure(hass: HomeAssistant, phones: Any, start: Any) -> None:
    sam = await phones.add("Sam")
    await phones.add("Kim")
    grid = await start()
    grid.async_add_category("Safety", critical=True)
    grid.async_add_column("Sam", sam)
    phones.broken = {"Sam"}
    assert await send(hass, "safety") == ["Kim"]
    phones.broken = {"Sam", "Kim"}
    with pytest.raises(HomeAssistantError):
        await send(hass, "safety")


async def test_phones_with_the_same_name(hass: HomeAssistant, phones: Any, start: Any) -> None:
    first = await phones.add("iPhone")
    second = await phones.add("iPhone", number=2)
    assert first != second
    grid = await start()
    grid.async_add_category("Laundry")
    grid.async_add_column("Sam", first, ["laundry"])
    assert await send(hass, "laundry", title="Done") == ["iPhone"]
    grid.async_add_column("Kim", second, ["laundry"])
    assert await send(hass, "laundry") == ["iPhone", "iPhone"]
    assert len(phones.pushed) == 3


async def test_an_empty_grid_loses_nothing(hass: HomeAssistant, phones: Any, start: Any) -> None:
    sam = await phones.add("Sam")
    grid = await start()
    assert await send(hass, "Mail") == ["Sam"]
    assert grid.async_add_column("Sam", sam).categories == ["mail"]


async def test_ticked_without_a_phone(hass: HomeAssistant, phones: Any, start: Any) -> None:
    kim = await phones.add("Kim")
    grid = await start()
    grid.async_add_category("Safety", critical=True)
    grid.async_add_column("Sam")
    grid.async_add_column("Kim", kim, [])
    assert await send(hass, "safety") == ["Kim"]


async def test_sensor_id_in_every_language(hass: HomeAssistant, phones: Any, start: Any) -> None:
    hass.config.language = "fr"
    await start()
    assert hass.states.get(SENSOR)


async def test_missing_phone_is_reported(hass: HomeAssistant, phones: Any, start: Any) -> None:
    sam = await phones.add("Sam")
    grid = await start()
    column = grid.async_add_column("Sam", sam)
    assert hass.states.get(SENSOR).state == "off"
    await phones.remove("Sam")
    await later(hass, 3)
    assert hass.states.get(SENSOR).state == "on"
    assert ir.async_get(hass).async_get_issue(DOMAIN, "phone_missing")
    new = await phones.add("Sam 2")
    grid.async_update_column(column.id, device_id=new)
    await hass.async_block_till_done()
    assert hass.states.get(SENSOR).state == "off"
    assert not ir.async_get(hass).async_get_issue(DOMAIN, "phone_missing")


async def test_survives_a_reload(
    hass: HomeAssistant, phones: Any, start: Any, entry: MockConfigEntry, hass_ws_client: Any
) -> None:
    sam = await phones.add("Sam")
    grid = await start()
    grid.async_add_category("Laundry", icon="mdi:washing-machine", description="Done")
    grid.async_add_column("Sam", sam, ["laundry"])
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe"})
    assert (await client.receive_json())["success"]
    before = (await client.receive_json())["event"]

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert "notification-relay" not in hass.data["frontend_panels"]
    assert hass.states.get(SENSOR).state == "unavailable"
    with pytest.raises(ServiceValidationError):
        await send(hass, "laundry")
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.data[DOMAIN] is not grid
    assert await send(hass, "laundry") == ["Sam"]
    # The page that was open follows the new one.
    hass.data[DOMAIN].async_update_category("laundry", description="Washer or dryer")
    event = {}
    while event.get("categories", [{}])[0].get("description") != "Washer or dryer":
        event = (await client.receive_json())["event"]
    assert event["columns"] == before["columns"]


async def test_page_commands(
    hass: HomeAssistant, phones: Any, start: Any, hass_ws_client: Any
) -> None:
    sam = await phones.add("Sam")
    await phones.add("Mac", "Apple", "Mac14,12")
    await phones.add("Car", "Aptiv", "Polestar")
    await phones.add("Tablet", "samsung", "SM-X910")
    grid = await start()
    grid.async_add_category("Safety", critical=True)
    grid.async_add_category("Laundry")
    client = await hass_ws_client(hass)

    async def ask(command: str, **data: Any) -> Any:
        await client.send_json_auto_id({"type": f"{DOMAIN}/column/{command}", **data})
        return await client.receive_json()

    added = (await ask("add"))["result"]["column_id"]
    assert grid.columns[0].categories == ["safety", "laundry"]
    assert not (await ask("test", column_id=added))["success"]
    assert (
        await ask(
            "update",
            column_id=added,
            name=" Sam ",
            device_id=sam,
            categories={"laundry": True, "safety": False},
        )
    )["success"]
    column = grid.columns[0]
    assert (column.name, column.device_id, column.phone_name) == ("Sam", sam, "Sam")
    assert column.categories == ["laundry"]
    assert (await ask("test", column_id=added))["success"]
    assert phones.names == ["Sam"]
    for wrong in (
        {"column_id": "nope", "name": "x"},
        {"column_id": added, "device_id": "nope"},
        {"column_id": added, "categories": {"nope": True}},
    ):
        assert not (await ask("update", **wrong))["success"]
    assert (await ask("update", column_id=added, device_id=None))["success"]
    assert grid.columns[0].device_id is None
    assert (await ask("remove", column_id=added))["success"]
    assert grid.columns == []

    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe"})
    await client.receive_json()
    state = (await client.receive_json())["event"]
    assert [(phone["name"], phone["is_phone"]) for phone in state["phones"]] == [
        ("Sam", True),
        ("Tablet", True),
        ("Car", False),
        ("Mac", False),
    ]
    assert state["can_edit"]


async def test_read_only_account(
    hass: HomeAssistant,
    phones: Any,
    start: Any,
    hass_ws_client: Any,
    hass_read_only_access_token: str,
    hass_read_only_user: MockUser,
) -> None:
    grid = await start()
    client = await hass_ws_client(hass, hass_read_only_access_token)
    await client.send_json_auto_id({"type": f"{DOMAIN}/column/add"})
    assert not (await client.receive_json())["success"]
    assert grid.columns == []
    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe"})
    await client.receive_json()
    assert not (await client.receive_json())["event"]["can_edit"]


async def test_categories_in_the_automation_editor(
    hass: HomeAssistant, phones: Any, start: Any
) -> None:
    grid = await start()
    grid.async_add_category("Laundry")
    described = (await async_get_all_descriptions(hass))[DOMAIN]
    options = described["send"]["fields"]["category"]["selector"]["select"]["options"]
    assert options == [{"value": "laundry", "label": "Laundry"}]


async def test_category_commands(
    hass: HomeAssistant, phones: Any, start: Any, hass_ws_client: Any
) -> None:
    sam = await phones.add("Sam")
    grid = await start()
    grid.async_add_column("Sam", sam)
    client = await hass_ws_client(hass)

    async def ask(command: str, **data: Any) -> Any:
        await client.send_json_auto_id({"type": f"{DOMAIN}/category/{command}", **data})
        return await client.receive_json()

    for name in ("Laundry", "Vacuums", "Doorbell"):
        assert (await ask("add", name=name))["success"]
    assert grid.columns[0].categories == ["laundry", "vacuums", "doorbell"]
    for wrong in ("laundry", "  ", ""):
        assert not (await ask("add", name=wrong))["success"]
    assert not (await ask("add", name="Mail", icon="nonsense"))["success"]
    assert not (await ask("update", category_id="vacuums", name="Laundry"))["success"]
    assert (await ask("update", category_id="doorbell", position=0, critical=True))["success"]
    assert [item.id for item in grid.categories] == ["doorbell", "laundry", "vacuums"]
    assert grid.categories[0].critical
    # Another one may take over a name that is free again, and automations keep both apart.
    assert (await ask("update", category_id="laundry", name="Washing"))["success"]
    assert (await ask("add", name="Laundry"))["result"]["category_id"] == "laundry_2"
    assert (await ask("remove", category_id="vacuums"))["success"]
    assert grid.columns[0].categories == ["laundry", "doorbell", "laundry_2"]
    assert not (await ask("remove", category_id="vacuums"))["success"]
