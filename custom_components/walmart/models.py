"""Runtime data of a Walmart config entry."""

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry

from .delivery import DeliveryTracker


@dataclass(slots=True)
class WalmartData:
    """Per config entry runtime data; one attribute per feature module."""

    delivery: DeliveryTracker


type WalmartConfigEntry = ConfigEntry[WalmartData]
