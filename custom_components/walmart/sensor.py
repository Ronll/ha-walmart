"""Sensor platform for Walmart."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .delivery import DeliveryStatus, DeliveryTracker, DeliveryUpdate
from .entity import WalmartEntity
from .models import WalmartConfigEntry

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001
    entry: WalmartConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Walmart sensors."""
    async_add_entities([DeliveryStatusSensor(entry, entry.runtime_data.delivery)])


class DeliveryStatusSensor(WalmartEntity, SensorEntity):
    """Latest Walmart delivery status."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [status.value for status in DeliveryStatus]

    def __init__(self, entry: WalmartConfigEntry, tracker: DeliveryTracker) -> None:
        """Initialise the sensor."""
        super().__init__(entry, "delivery_status")
        self._tracker = tracker

    async def async_added_to_hass(self) -> None:
        """Subscribe to tracker updates."""
        await super().async_added_to_hass()
        self.async_on_remove(self._tracker.async_add_listener(self._handle_update))

    @callback
    def _handle_update(self, update: DeliveryUpdate, fresh: bool) -> None:  # noqa: ARG002, FBT001
        self.async_write_ha_state()

    @property
    def native_value(self) -> str | None:
        """Return the latest status."""
        update = self._tracker.last_update
        return update.status.value if update else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return details of the email behind the latest status."""
        if (update := self._tracker.last_update) is None:
            return None
        return {
            "subject": update.subject,
            "items": update.items,
            "eta": update.eta,
            "received": update.received.isoformat() if update.received else None,
            "announcement": update.announcement,
        }
