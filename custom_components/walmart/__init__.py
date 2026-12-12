"""The Walmart integration."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import CONF_IMAP_ENTRY_ID
from .delivery import DeliveryOptions, DeliveryTracker
from .delivery.tracker import STORAGE_VERSION, StoredData, storage_key
from .models import WalmartConfigEntry, WalmartData

PLATFORMS: list[Platform] = [Platform.EVENT, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: WalmartConfigEntry) -> bool:
    """Set up Walmart from a config entry."""
    delivery = DeliveryTracker(
        hass,
        entry.entry_id,
        DeliveryOptions.from_mapping(entry.options),
        entry.data.get(CONF_IMAP_ENTRY_ID),
    )
    await delivery.async_load()
    entry.async_on_unload(delivery.async_start())
    entry.runtime_data = WalmartData(delivery=delivery)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: WalmartConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: WalmartConfigEntry) -> None:
    """Delete persisted data when a config entry is removed."""
    await Store[StoredData](
        hass, STORAGE_VERSION, storage_key(entry.entry_id)
    ).async_remove()
