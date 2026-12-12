"""Runtime data of a Walmart config entry."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry

from .delivery import DeliveryTracker


@dataclass(slots=True)
class WalmartData:
    """Per config entry runtime data; one attribute per feature module."""

    delivery: DeliveryTracker


type WalmartConfigEntry = ConfigEntry[WalmartData]
