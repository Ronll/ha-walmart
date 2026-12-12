"""Tests for the IMAP event driven delivery tracker and its entities."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
)

from custom_components.walmart.const import EVENT_IMAP_CONTENT
from custom_components.walmart.delivery import EVENT_DELIVERY_STATUS_CHANGED
from custom_components.walmart.delivery.tracker import STORAGE_VERSION, storage_key
from homeassistant.const import STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from tests.conftest import NOW, email_by_id, get_state, imap_event

SENSOR = "sensor.walmart_delivery_status"
EVENT = "event.walmart_delivery"


async def _fire(hass: HomeAssistant, data: dict[str, object]) -> None:
    hass.bus.async_fire(EVENT_IMAP_CONTENT, data)
    await hass.async_block_till_done()


async def test_status_flow(
    hass: HomeAssistant, setup_integration: MockConfigEntry, imap_entry: MockConfigEntry
) -> None:
    """Order -> arriving -> delivered updates the sensor, event entity and bus."""
    events = async_capture_events(hass, EVENT_DELIVERY_STATUS_CHANGED)
    assert get_state(hass, SENSOR).state == STATE_UNKNOWN
    assert get_state(hass, EVENT).state == STATE_UNKNOWN

    order = email_by_id("inhome_order_confirmation")
    await _fire(
        hass,
        imap_event(
            imap_entry.entry_id,
            order["subject"],
            date=NOW - timedelta(hours=2),
            text=order["snippet"],
        ),
    )
    arriving = email_by_id("package_arriving")
    await _fire(
        hass,
        imap_event(
            imap_entry.entry_id, arriving["subject"], date=NOW - timedelta(hours=1)
        ),
    )
    delivered = email_by_id("delivered")
    await _fire(hass, imap_event(imap_entry.entry_id, delivered["subject"]))

    assert [event.data["status"] for event in events] == [
        "ordered",
        "arriving",
        "delivered",
    ]
    assert [event.data["previous_status"] for event in events] == [
        None,
        "ordered",
        "arriving",
    ]
    assert events[0].data["items"] == "Magic Spoon Blueberry... + 10 items"
    assert (
        events[1].data["announcement"]
        == "Your Walmart order is arriving by Sat, Dec 12."
    )
    assert events[2].data == {
        "config_entry_id": setup_integration.entry_id,
        "status": "delivered",
        "previous_status": "arriving",
        "subject": delivered["subject"],
        "items": "Chosen Foods 100% Pure... +11 items",
        "eta": None,
        "received": NOW.isoformat(),
        "announcement": "Your Walmart order has been delivered.",
    }

    sensor = get_state(hass, SENSOR)
    assert sensor.state == "delivered"
    assert sensor.attributes["subject"] == delivered["subject"]
    assert sensor.attributes["items"] == "Chosen Foods 100% Pure... +11 items"
    assert sensor.attributes["received"] == NOW.isoformat()
    assert sensor.attributes["announcement"] == "Your Walmart order has been delivered."

    event_state = get_state(hass, EVENT)
    assert event_state.state.startswith("2026-12-12T15:00:00")
    assert event_state.attributes["event_type"] == "delivered"
    assert (
        event_state.attributes["announcement"]
        == "Your Walmart order has been delivered."
    )


async def test_same_status_new_order_announces_again(
    hass: HomeAssistant, setup_integration: MockConfigEntry, imap_entry: MockConfigEntry
) -> None:
    """A second delivered email (another order) fires again."""
    events = async_capture_events(hass, EVENT_DELIVERY_STATUS_CHANGED)
    await _fire(
        hass,
        imap_event(
            imap_entry.entry_id, "Delivered: Eggs", date=NOW - timedelta(1 / 24)
        ),
    )
    await _fire(hass, imap_event(imap_entry.entry_id, "Delivered: Milk"))
    assert [event.data["subject"] for event in events] == [
        "Delivered: Eggs",
        "Delivered: Milk",
    ]


async def test_ignored_events(
    hass: HomeAssistant, setup_integration: MockConfigEntry, imap_entry: MockConfigEntry
) -> None:
    """Refunds, other senders, other mailboxes and repeats are ignored."""
    events = async_capture_events(hass, EVENT_DELIVERY_STATUS_CHANGED)
    entry_id = imap_entry.entry_id
    await _fire(hass, imap_event(entry_id, email_by_id("refund")["subject"]))
    await _fire(
        hass, imap_event(entry_id, "Delivered: Eggs", sender="news@walmart.com")
    )
    await _fire(
        hass, imap_event(entry_id, "Delivered: Eggs", sender="help@evil.example")
    )
    await _fire(hass, imap_event("other_imap_entry", "Delivered: Eggs"))
    await _fire(hass, imap_event(entry_id, "Delivered: Eggs", initial=False))
    assert events == []
    assert get_state(hass, SENSOR).state == STATE_UNKNOWN


async def test_duplicate_after_restart_is_not_announced(
    hass: HomeAssistant, setup_integration: MockConfigEntry, imap_entry: MockConfigEntry
) -> None:
    """Core IMAP re-sends the latest email on start; it is announced only once."""
    events = async_capture_events(hass, EVENT_DELIVERY_STATUS_CHANGED)
    data = imap_event(imap_entry.entry_id, "Delivered: Eggs")
    await _fire(hass, data)
    await _fire(hass, data)
    assert len(events) == 1

    assert await hass.config_entries.async_reload(setup_integration.entry_id)
    await hass.async_block_till_done()
    assert get_state(hass, SENSOR).state == "delivered"
    assert get_state(hass, SENSOR).attributes["subject"] == "Delivered: Eggs"

    await _fire(hass, data)
    assert len(events) == 1


async def test_stale_and_out_of_order_emails(
    hass: HomeAssistant, setup_integration: MockConfigEntry, imap_entry: MockConfigEntry
) -> None:
    """Old emails update the sensor silently; older-than-current ones are dropped."""
    events = async_capture_events(hass, EVENT_DELIVERY_STATUS_CHANGED)
    entry_id = imap_entry.entry_id
    await _fire(
        hass, imap_event(entry_id, "Delivered: Eggs", date=NOW - timedelta(days=3))
    )
    assert events == []
    assert get_state(hass, SENSOR).state == "delivered"
    assert get_state(hass, EVENT).state == STATE_UNKNOWN

    await _fire(
        hass,
        imap_event(entry_id, "Package arriving by Fri", date=NOW - timedelta(days=4)),
    )
    assert get_state(hass, SENSOR).state == "delivered"
    assert events == []


async def test_date_formats(
    hass: HomeAssistant,
    setup_integration: MockConfigEntry,
    imap_entry: MockConfigEntry,
    frozen_now: FrozenDateTimeFactory,
) -> None:
    """String, naive and missing dates are handled."""
    events = async_capture_events(hass, EVENT_DELIVERY_STATUS_CHANGED)
    entry_id = imap_entry.entry_id
    await _fire(
        hass,
        imap_event(
            entry_id,
            "Thanks for your order",
            date=(NOW - timedelta(hours=3)).isoformat(),
        ),
    )
    await _fire(
        hass,
        imap_event(
            entry_id,
            "Arriving today",
            date=dt_util.as_local(NOW - timedelta(hours=2)).replace(tzinfo=None),
        ),
    )
    frozen_now.tick(60)
    await _fire(hass, imap_event(entry_id, "Your driver is on the way", date=None))
    assert [event.data["status"] for event in events] == [
        "ordered",
        "arriving",
        "on_its_way",
    ]
    assert events[2].data["received"] == (NOW + timedelta(seconds=60)).isoformat()


async def test_restores_seen_without_last_update(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    imap_entry: MockConfigEntry,
    hass_storage: dict[str, Any],
    frozen_now: FrozenDateTimeFactory,
) -> None:
    """Stored fingerprints are honoured even without a stored status."""
    hass_storage[storage_key(config_entry.entry_id)] = {
        "version": STORAGE_VERSION,
        "minor_version": 1,
        "key": storage_key(config_entry.entry_id),
        "data": {"last_update": None, "seen": [f"{NOW.isoformat()}|Delivered: Eggs"]},
    }
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    events = async_capture_events(hass, EVENT_DELIVERY_STATUS_CHANGED)
    await _fire(hass, imap_event(imap_entry.entry_id, "Delivered: Eggs"))
    assert events == []
    assert get_state(hass, SENSOR).state == STATE_UNKNOWN
