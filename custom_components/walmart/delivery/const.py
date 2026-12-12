"""Constants for the delivery status feature."""

from __future__ import annotations

from enum import StrEnum
from typing import Final


class DeliveryStatus(StrEnum):
    """Delivery status derived from a Walmart email."""

    ORDERED = "ordered"
    ARRIVING = "arriving"
    ON_ITS_WAY = "on_its_way"
    DELIVERED = "delivered"
    DELAYED = "delayed"
    CANCELED = "canceled"


EVENT_DELIVERY_STATUS_CHANGED: Final = "walmart_delivery_status_changed"

CONF_SENDERS: Final = "senders"
CONF_IGNORE_KEYWORDS: Final = "ignore_keywords"
CONF_MAX_AGE_HOURS: Final = "max_age_hours"


def keywords_option(status: DeliveryStatus) -> str:
    """Return the options key that holds the subject keywords of a status."""
    return f"keywords_{status}"


# Order matters: the first status with a matching keyword wins. Problem states
# come first so "Delivery delayed" is not read as "delivered"-ish, and
# "delivered" beats "on its way" when a subject mentions both.
STATUS_PRIORITY: Final[tuple[DeliveryStatus, ...]] = (
    DeliveryStatus.CANCELED,
    DeliveryStatus.DELAYED,
    DeliveryStatus.DELIVERED,
    DeliveryStatus.ON_ITS_WAY,
    DeliveryStatus.ARRIVING,
    DeliveryStatus.ORDERED,
)

DEFAULT_SENDERS: Final[tuple[str, ...]] = ("help@walmart.com",)
DEFAULT_MAX_AGE_HOURS: Final = 24

# Matched case-insensitively against the subject "headline" (the part before
# the first ": "), never against item names.
DEFAULT_KEYWORDS: Final[dict[DeliveryStatus, tuple[str, ...]]] = {
    DeliveryStatus.ORDERED: (
        "thanks for your",
        "order received",
        "order confirmed",
        "order placed",
        "we got your order",
    ),
    DeliveryStatus.ARRIVING: (
        "arriving",
        "arrives",
        "shipped",
        "delivery scheduled",
    ),
    DeliveryStatus.ON_ITS_WAY: (
        "on its way",
        "on it's way",
        "on the way",
        "out for delivery",
        "heading your way",
        "driver",
        "almost there",
        "nearby",
    ),
    DeliveryStatus.DELIVERED: ("delivered",),
    DeliveryStatus.DELAYED: (
        "delayed",
        "delay",
        "running late",
        "couldn't deliver",
        "unable to deliver",
        "undelivered",
    ),
    DeliveryStatus.CANCELED: (
        "canceled",
        "cancelled",
        "cancellation",
    ),
}

DEFAULT_IGNORE_KEYWORDS: Final[tuple[str, ...]] = (
    "refund",
    "return",
    "survey",
    "review",
    "feedback",
    "receipt",
)

ANNOUNCEMENTS: Final[dict[DeliveryStatus, str]] = {
    DeliveryStatus.ORDERED: "Your Walmart order has been placed.",
    DeliveryStatus.ARRIVING: "Your Walmart order is arriving{eta}.",
    DeliveryStatus.ON_ITS_WAY: "Your Walmart order is on its way.",
    DeliveryStatus.DELIVERED: "Your Walmart order has been delivered.",
    DeliveryStatus.DELAYED: "Your Walmart order is delayed.",
    DeliveryStatus.CANCELED: "Your Walmart order was canceled.",
}
