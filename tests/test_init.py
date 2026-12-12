"""Tests for setting up and removing the Walmart integration."""

from __future__ import annotations

from typing import Any

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.walmart.const import EVENT_IMAP_CONTENT
from custom_components.walmart.delivery.tracker import storage_key
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from tests.conftest import imap_event


def _state(entry: MockConfigEntry) -> ConfigEntryState:
    """Read the state without mypy narrowing it across awaits."""
    state: ConfigEntryState = entry.state
    return state


async def test_setup_unload_remove(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    imap_entry: MockConfigEntry,
    hass_storage: dict[str, Any],
) -> None:
    """The entry loads, unloads and deletes its storage when removed."""
    entry = setup_integration
    assert entry.state is ConfigEntryState.LOADED
    hass.bus.async_fire(
        EVENT_IMAP_CONTENT, imap_event(imap_entry.entry_id, "Delivered: Eggs")
    )
    await hass.async_block_till_done()
    assert storage_key(entry.entry_id) in hass_storage

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert _state(entry) is ConfigEntryState.NOT_LOADED
    assert hass.bus.async_listeners().get(EVENT_IMAP_CONTENT, 0) == 0

    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert storage_key(entry.entry_id) not in hass_storage
