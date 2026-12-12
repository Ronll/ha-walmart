"""Shared fixtures for the Walmart tests."""

from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
from typing import Any

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.walmart.const import CONF_IMAP_ENTRY_ID, DOMAIN, IMAP_DOMAIN
from custom_components.walmart.delivery import DeliveryOptions
from homeassistant.core import HomeAssistant, State
from homeassistant.util import dt as dt_util

FIXTURES = Path(__file__).parent / "fixtures"
NOW = datetime(2026, 12, 12, 15, 0, tzinfo=dt_util.UTC)
WALMART_SENDER = "help@walmart.com"


def load_emails() -> list[dict[str, Any]]:
    """Return the sample Walmart emails."""
    emails: list[dict[str, Any]] = json.loads(
        (FIXTURES / "walmart_emails.json").read_text(encoding="utf-8")
    )
    return emails


def email_by_id(email_id: str) -> dict[str, Any]:
    """Return one sample email."""
    return next(email for email in load_emails() if email["id"] == email_id)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable loading custom integrations in every test."""


@pytest.fixture
def frozen_now(freezer: FrozenDateTimeFactory) -> FrozenDateTimeFactory:
    """Freeze time at :data:`NOW`."""
    freezer.move_to(NOW)
    return freezer


@pytest.fixture
def imap_entry(hass: HomeAssistant) -> MockConfigEntry:
    """Return a (not loaded) core IMAP config entry."""
    entry = MockConfigEntry(domain=IMAP_DOMAIN, title="me@example.com")
    entry.add_to_hass(hass)
    return entry


@pytest.fixture
def config_entry(hass: HomeAssistant, imap_entry: MockConfigEntry) -> MockConfigEntry:
    """Return a Walmart config entry bound to the IMAP entry."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Walmart (me@example.com)",
        unique_id=imap_entry.entry_id,
        data={CONF_IMAP_ENTRY_ID: imap_entry.entry_id},
        options=DeliveryOptions().as_mapping(),
    )
    entry.add_to_hass(hass)
    return entry


@pytest.fixture
async def setup_integration(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    frozen_now: FrozenDateTimeFactory,
) -> MockConfigEntry:
    """Set up the Walmart integration."""
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return config_entry


def get_state(hass: HomeAssistant, entity_id: str) -> State:
    """Return the state of an entity, failing if it does not exist."""
    state = hass.states.get(entity_id)
    assert state is not None, entity_id
    return state


def imap_event(
    imap_entry_id: str,
    subject: str,
    *,
    sender: str = WALMART_SENDER,
    date: datetime | str | None = NOW,
    initial: bool = True,
    text: str | None = None,
) -> dict[str, Any]:
    """Build an ``imap_content`` event payload like core IMAP fires it."""
    data: dict[str, Any] = {
        "entry_id": imap_entry_id,
        "server": "imap.gmail.com",
        "username": "me@example.com",
        "search": "UnDeleted",
        "folder": "INBOX",
        "initial": initial,
        "date": date,
        "sender": sender,
        "subject": subject,
        "uid": "42",
        "parts": {},
    }
    if text is not None:
        data["text"] = text
    return data
