"""The Walmart integration."""

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.storage import Store
from homeassistant.helpers.typing import ConfigType

from .cart import async_setup_services as async_setup_cart_services
from .const import CONF_IMAP_ENTRY_ID, DOMAIN, LOGGER
from .delivery import DeliveryOptions, DeliveryTracker
from .delivery.tracker import STORAGE_VERSION, StoredData, storage_key
from .models import WalmartConfigEntry, WalmartData

PLATFORMS: list[Platform] = [Platform.EVENT, Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:  # noqa: ARG001
    """Register the integration's actions (once, not per config entry)."""
    async_setup_cart_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: WalmartConfigEntry) -> None:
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


async def async_unload_entry(hass: HomeAssistant, entry: WalmartConfigEntry) -> None:
    """Unload a config entry."""
    await hass.config_entries.async_unload_platforms_or_raise(entry, PLATFORMS)


async def async_migrate_entry(hass: HomeAssistant, entry: WalmartConfigEntry) -> None:  # noqa: ARG001
    """Migrate an old config entry to the current config flow version.

    Version 1.1 is the first version, so there is nothing to migrate yet. When
    the shape of ``entry.data`` or ``entry.options`` changes, bump
    ``VERSION`` (breaking) or ``MINOR_VERSION`` (additive) in the config flow
    and add one guarded step per version here, for example::

        if entry.version == 1 and entry.minor_version < 2:
            hass.config_entries.async_update_entry(
                entry, options={**entry.options, "new_key": DEFAULT}, minor_version=2
            )

    Leave entries with an unknown (newer) minor version alone. Raise
    ``ConfigEntryNotReady`` to retry later or ``ConfigEntryError`` to fail.
    """
    LOGGER.debug(
        "Config entry %s is at version %s.%s; no migration needed",
        entry.entry_id,
        entry.version,
        entry.minor_version,
    )


async def async_remove_entry(hass: HomeAssistant, entry: WalmartConfigEntry) -> None:
    """Delete persisted data when a config entry is removed."""
    await Store[StoredData](
        hass, STORAGE_VERSION, storage_key(entry.entry_id)
    ).async_remove()
