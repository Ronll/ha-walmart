"""Event platform for Walmart."""

from typing import override

from homeassistant.components.event import EventEntity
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
    """Set up Walmart event entities."""
    async_add_entities([DeliveryEvent(entry, entry.runtime_data.delivery)])


class DeliveryEvent(WalmartEntity, EventEntity):
    """Fires once per new Walmart delivery email; event type is the status."""

    _attr_event_types = [status.value for status in DeliveryStatus]

    def __init__(self, entry: WalmartConfigEntry, tracker: DeliveryTracker) -> None:
        """Initialise the event entity."""
        super().__init__(entry, "delivery")
        self._tracker = tracker

    @override
    async def async_added_to_hass(self) -> None:
        """Subscribe to tracker updates."""
        await super().async_added_to_hass()
        self.async_on_remove(self._tracker.async_add_listener(self._handle_update))

    @callback
    def _handle_update(self, update: DeliveryUpdate, fresh: bool) -> None:  # noqa: FBT001
        if not fresh:
            return
        self._trigger_event(
            update.status.value,
            {
                "subject": update.subject,
                "items": update.items,
                "eta": update.eta,
                "announcement": update.announcement,
            },
        )
        self.async_write_ha_state()
