"""Tests for the Walmart config and options flows."""

from __future__ import annotations

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.walmart.config_flow import ALL_MAILBOXES
from custom_components.walmart.const import CONF_IMAP_ENTRY_ID, DOMAIN, IMAP_DOMAIN
from custom_components.walmart.delivery import DeliveryOptions, DeliveryStatus
from custom_components.walmart.delivery.const import (
    CONF_IGNORE_KEYWORDS,
    CONF_MAX_AGE_HOURS,
    CONF_SENDERS,
    keywords_option,
)
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType


async def test_abort_without_imap(hass: HomeAssistant) -> None:
    """The flow explains that core IMAP must be set up first."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "imap_not_configured"


async def test_user_flow(hass: HomeAssistant, imap_entry: MockConfigEntry) -> None:
    """Pick an IMAP mailbox and create the entry with default options."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_IMAP_ENTRY_ID: imap_entry.entry_id}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Walmart (me@example.com)"
    assert result["data"] == {CONF_IMAP_ENTRY_ID: imap_entry.entry_id}
    assert result["options"] == DeliveryOptions().as_mapping()
    assert result["result"].unique_id == imap_entry.entry_id

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_IMAP_ENTRY_ID: imap_entry.entry_id}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_user_flow_all_mailboxes(hass: HomeAssistant) -> None:
    """Leaving the mailbox empty listens to every IMAP entry."""
    MockConfigEntry(domain=IMAP_DOMAIN, title="a").add_to_hass(hass)
    MockConfigEntry(domain=IMAP_DOMAIN, title="b").add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Walmart"
    assert result["data"] == {CONF_IMAP_ENTRY_ID: None}
    assert result["result"].unique_id == ALL_MAILBOXES


async def test_options_flow(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    """Options are normalised, validated and saved."""
    entry = setup_integration
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_SENDERS: ["  "], CONF_MAX_AGE_HOURS: 12}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_SENDERS: "no_senders"}

    on_its_way = keywords_option(DeliveryStatus.ON_ITS_WAY)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_SENDERS: ["Help@Walmart.com", "walmart.com"],
            on_its_way: ["En Route", "en route"],
            CONF_IGNORE_KEYWORDS: ["Refund"],
            CONF_MAX_AGE_HOURS: 12,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options[CONF_SENDERS] == ["help@walmart.com", "walmart.com"]
    assert entry.options[on_its_way] == ["en route"]
    assert entry.options[keywords_option(DeliveryStatus.DELIVERED)] == []
    assert entry.options[CONF_MAX_AGE_HOURS] == 12
    tracker = entry.runtime_data.delivery
    assert tracker.options.keywords[DeliveryStatus.ON_ITS_WAY] == ("en route",)
