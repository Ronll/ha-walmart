"""Tests for the pure Walmart email classifier."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pytest

from custom_components.walmart.delivery import (
    DeliveryOptions,
    DeliveryStatus,
    DeliveryUpdate,
    classify,
)
from custom_components.walmart.delivery.classifier import clean_list
from custom_components.walmart.delivery.const import (
    CONF_IGNORE_KEYWORDS,
    CONF_MAX_AGE_HOURS,
    CONF_SENDERS,
    DEFAULT_KEYWORDS,
    keywords_option,
)
from homeassistant.util import dt as dt_util
from tests.conftest import load_emails

DEFAULTS = DeliveryOptions()


@pytest.mark.parametrize("email", load_emails(), ids=lambda email: email["id"])
def test_real_samples(email: dict[str, Any]) -> None:
    """The owner's real Walmart emails are classified correctly."""
    update = classify(email["subject"], DEFAULTS, email["snippet"])
    if email["status"] is None:
        assert update is None
        return
    assert update is not None
    assert update.status == DeliveryStatus(email["status"])
    assert update.subject == email["subject"]
    assert update.items == email["items"]
    assert update.eta == email["eta"]


def test_refund_is_ignored_even_with_status_words() -> None:
    """Refund emails never become a delivery status."""
    assert classify("You're getting a $65.60 refund: [Gold Peak ...]", DEFAULTS) is None
    assert classify("Refund for your delivered order", DEFAULTS) is None


@pytest.mark.parametrize(
    ("subject", "status", "eta"),
    [
        ("Your order is out for delivery", DeliveryStatus.ON_ITS_WAY, None),
        ("Your driver is on the way", DeliveryStatus.ON_ITS_WAY, None),
        ("Your InHome delivery is on its way", DeliveryStatus.ON_ITS_WAY, None),
        (
            (
                "Your order\N{RIGHT SINGLE QUOTATION MARK}s "
                "on it\N{RIGHT SINGLE QUOTATION MARK}s way"
            ),
            DeliveryStatus.ON_ITS_WAY,
            None,
        ),
        ("Arriving today: Bananas + 3 items", DeliveryStatus.ARRIVING, "today"),
        ("Shipped: Paper towels", DeliveryStatus.ARRIVING, None),
        ("Your delivery is delayed", DeliveryStatus.DELAYED, None),
        ("Canceled: Milk and 2 other items", DeliveryStatus.CANCELED, None),
        ("Your order was cancelled", DeliveryStatus.CANCELED, None),
        ("Delivered: Eggs", DeliveryStatus.DELIVERED, None),
        ("Your order has been delivered", DeliveryStatus.DELIVERED, None),
        ("Package arriving by 10:30am: Coffee", DeliveryStatus.ARRIVING, "by 10:30am"),
    ],
)
def test_subject_variants(
    subject: str, status: DeliveryStatus, eta: str | None
) -> None:
    """Common Walmart subject phrasings map to the right status."""
    update = classify(subject, DEFAULTS)
    assert update is not None
    assert update.status == status
    assert update.eta == eta


@pytest.mark.parametrize(
    "subject",
    ["", "   ", "Rollbacks you'll love", "Your Walmart+ membership"],
)
def test_not_a_status(subject: str) -> None:
    """Marketing and account emails are not statuses."""
    assert classify(subject, DEFAULTS) is None


def test_item_names_never_trigger() -> None:
    """Only the headline is matched; product names are just items."""
    update = classify("Package arriving by Mon: Delivered Fresh Bread", DEFAULTS)
    assert update is not None
    assert update.status == DeliveryStatus.ARRIVING
    assert update.items == "Delivered Fresh Bread"
    assert classify("Hello: Delivered Fresh Bread", DEFAULTS) is None


def test_items_from_text() -> None:
    """Items are parsed from the email body when the subject has none."""
    text = "Hi Ron,\nWe're on it! Magic Spoon Blueberry... + 10 items\nView order"
    update = classify("Thanks for your InHome delivery order, Ron", DEFAULTS, text)
    assert update is not None
    assert update.items == "Magic Spoon Blueberry... + 10 items"
    no_items = classify("Thanks for your order", DEFAULTS, "Nothing here")
    assert no_items is not None
    assert no_items.items is None


def test_custom_keywords() -> None:
    """Keywords per status and ignore keywords come from the options."""
    options = DeliveryOptions.from_mapping(
        {
            keywords_option(DeliveryStatus.ON_ITS_WAY): ["En Route"],
            keywords_option(DeliveryStatus.DELIVERED): [],
            CONF_IGNORE_KEYWORDS: "promo, refund",
        }
    )
    assert options.keywords[DeliveryStatus.ON_ITS_WAY] == ("en route",)
    assert (
        options.keywords[DeliveryStatus.ORDERED]
        == DEFAULT_KEYWORDS[DeliveryStatus.ORDERED]
    )
    update = classify("Your order is en route", options)
    assert update is not None
    assert update.status == DeliveryStatus.ON_ITS_WAY
    assert classify("Delivered: Eggs", options) is None
    assert classify("Promo arriving soon", options) is None


def test_options_round_trip() -> None:
    """Serialising and parsing options is lossless."""
    options = DeliveryOptions.from_mapping(
        {CONF_SENDERS: ["Help@Walmart.com"], CONF_MAX_AGE_HOURS: 6}
    )
    assert options.senders == ("help@walmart.com",)
    assert options.max_age_hours == 6
    assert DeliveryOptions.from_mapping(options.as_mapping()) == options
    assert DeliveryOptions.from_mapping({}) == DEFAULTS


def test_clean_list() -> None:
    """Keyword lists are normalised and de-duplicated."""
    assert clean_list(" A,  b ,,a,B c ") == ("a", "b", "b c")
    assert clean_list(None) == ()
    assert clean_list(["X", "x", ""]) == ("x",)


@pytest.mark.parametrize(
    ("sender", "senders", "expected"),
    [
        ("help@walmart.com", ("help@walmart.com",), True),
        ("HELP@Walmart.com", ("help@walmart.com",), True),
        ("promo@walmart.com", ("help@walmart.com",), False),
        ("promo@walmart.com", ("walmart.com",), True),
        ("help@email.walmart.com", ("walmart.com",), True),
        ("help@notwalmart.com", ("walmart.com",), False),
        ("", ("walmart.com",), False),
    ],
)
def test_sender_matches(sender: str, senders: tuple[str, ...], expected: bool) -> None:  # noqa: FBT001
    """Senders match exactly; bare domains match the domain and sub-domains."""
    assert DeliveryOptions(senders=senders).sender_matches(sender) is expected


def test_update_serialisation_and_announcement() -> None:
    """Updates survive storage and produce speakable announcements."""
    received = datetime(2026, 12, 12, 9, 30, tzinfo=dt_util.UTC)
    update = DeliveryUpdate(
        status=DeliveryStatus.ARRIVING,
        subject="Package arriving by Sat, Dec 12",
        eta="by Sat, Dec 12",
        received=received,
    )
    assert DeliveryUpdate.from_dict(update.as_dict()) == update
    assert update.announcement == "Your Walmart order is arriving by Sat, Dec 12."
    bare = DeliveryUpdate(status=DeliveryStatus.ARRIVING, subject="Arriving soon")
    assert bare.as_dict()["received"] is None
    assert DeliveryUpdate.from_dict(bare.as_dict()) == bare
    assert bare.announcement == "Your Walmart order is arriving."
    delivered = DeliveryUpdate(status=DeliveryStatus.DELIVERED, subject="Delivered: x")
    assert delivered.announcement == "Your Walmart order has been delivered."
