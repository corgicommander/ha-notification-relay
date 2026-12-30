"""The phones that Home Assistant's app is installed on."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.mobile_app.const import (
    DATA_CONFIG_ENTRIES,
    DATA_DEVICES,
    DATA_NOTIFY,
    DOMAIN as MOBILE_APP,
)
from homeassistant.components.mobile_app.util import (
    get_notify_service,
    supports_push,
    webhook_id_from_device_id,
)
from homeassistant.core import Context, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr

# The Android app also runs in cars, which are no phones. Some name the maker of
# the car as the model.
CARS = {
    *("acura", "aptiv", "cadillac", "chevrolet", "ford", "gm", "gmc", "honda", "lincoln"),
    *("nissan", "polestar", "porsche", "renault", "volvo"),
}


@dataclass(frozen=True, slots=True)
class Phone:
    """A device with the app that can receive pushes."""

    device_id: str
    name: str
    is_phone: bool


def _is_phone(manufacturer: str, model: str) -> bool:
    """Whether this is a phone or tablet, not a computer or a car."""
    if manufacturer.lower() == "apple":
        return model.startswith(("iPhone", "iPad", "iPod"))
    return CARS.isdisjoint(f"{manufacturer} {model}".lower().split())


@callback
def async_phones(hass: HomeAssistant) -> dict[str, Phone]:
    """Everything that can receive pushes, by device id: phones first, then by name."""
    data = hass.data.get(MOBILE_APP)
    if not data:
        return {}
    registry = dr.async_get(hass)
    phones = []
    for webhook_id, known in data[DATA_DEVICES].items():
        entry = data[DATA_CONFIG_ENTRIES].get(webhook_id)
        if entry is None or not supports_push(hass, webhook_id):
            continue
        device = registry.async_get(known.id) or known
        phones.append(
            Phone(
                device.id,
                device.name_by_user or device.name or entry.title,
                _is_phone(entry.data.get("manufacturer") or "", entry.data.get("model") or ""),
            )
        )
    phones.sort(key=lambda phone: (not phone.is_phone, phone.name.casefold()))
    return {phone.device_id: phone for phone in phones}


async def async_push(
    hass: HomeAssistant, device_id: str, payload: dict[str, Any], context: Context | None = None
) -> None:
    """Send to one phone."""
    webhook_id = webhook_id_from_device_id(hass, device_id)
    if webhook_id is None:
        raise HomeAssistantError("This phone is no longer connected to Home Assistant")
    if service := get_notify_service(hass, webhook_id):
        await hass.services.async_call("notify", service, payload, blocking=True, context=context)
        return
    # Of phones with the same name only one has a notify action of its own.
    await hass.data[MOBILE_APP][DATA_NOTIFY].async_send_message(**payload, target=[webhook_id])
