"""Tests for the Walmart diagnostics."""

from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.diagnostics import get_diagnostics_for_config_entry
from pytest_homeassistant.typing import ClientSessionGenerator
from syrupy.assertion import SnapshotAssertion

from custom_components.walmart.const import EVENT_IMAP_CONTENT
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from tests.conftest import imap_event


async def test_diagnostics(
    hass: HomeAssistant,
    # Before hass_client: time is frozen before the access token is issued.
    setup_integration: MockConfigEntry,
    hass_client: ClientSessionGenerator,
    imap_entry: MockConfigEntry,
    snapshot: SnapshotAssertion,
) -> None:
    """Diagnostics show the state but redact subjects, items and senders."""
    assert await async_setup_component(hass, "diagnostics", {})
    hass.bus.async_fire(
        EVENT_IMAP_CONTENT,
        imap_event(
            imap_entry.entry_id, "Delivered: Jane's Groceries 123 Main St... +2 items"
        ),
    )
    await hass.async_block_till_done()

    diagnostics = await get_diagnostics_for_config_entry(
        hass, hass_client, setup_integration
    )
    assert diagnostics == snapshot
    assert "Jane" not in str(diagnostics)
    assert "help@walmart.com" not in str(diagnostics)
