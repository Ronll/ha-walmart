"""Base entity shared by all Walmart features."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN, NAME
from .models import WalmartConfigEntry


class WalmartEntity(Entity):
    """An entity attached to the Walmart service device of a config entry."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, entry: WalmartConfigEntry, key: str) -> None:
        """Initialise the entity."""
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=NAME,
            manufacturer=NAME,
            entry_type=DeviceEntryType.SERVICE,
        )
