"""Delivery status feature: classify Walmart delivery emails from core IMAP."""

from .classifier import DeliveryOptions, DeliveryUpdate, classify
from .const import EVENT_DELIVERY_STATUS_CHANGED, DeliveryStatus
from .tracker import DeliveryTracker

__all__ = [
    "EVENT_DELIVERY_STATUS_CHANGED",
    "DeliveryOptions",
    "DeliveryStatus",
    "DeliveryTracker",
    "DeliveryUpdate",
    "classify",
]
