"""Listen for core IMAP events and turn Walmart emails into delivery updates."""

from collections.abc import Callable, Mapping
from dataclasses import replace
from datetime import datetime, timedelta
from typing import Any, Final, TypedDict

from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from ..const import DOMAIN, EVENT_IMAP_CONTENT, LOGGER
from .classifier import DeliveryOptions, DeliveryUpdate, classify
from .const import EVENT_DELIVERY_STATUS_CHANGED

STORAGE_VERSION: Final = 1
MAX_SEEN: Final = 50

type UpdateListener = Callable[[DeliveryUpdate, bool], None]
"""Called with the new update and whether it is fresh enough to announce."""


class StoredData(TypedDict):
    """Persisted tracker state."""

    last_update: dict[str, Any] | None
    seen: list[str]


def _parse_date(value: object) -> datetime | None:
    """Return an aware datetime from an IMAP event ``date`` value."""
    if isinstance(value, datetime):
        parsed: datetime | None = value
    elif isinstance(value, str):
        parsed = dt_util.parse_datetime(value)
    else:
        parsed = None
    if parsed is not None and parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt_util.get_default_time_zone())
    return parsed


class DeliveryTracker:
    """Track the latest Walmart delivery status of one config entry."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        options: DeliveryOptions,
        imap_entry_id: str | None = None,
    ) -> None:
        """Initialise the tracker."""
        self.hass = hass
        self.entry_id = entry_id
        self.options = options
        self.imap_entry_id = imap_entry_id
        self.last_update: DeliveryUpdate | None = None
        self._seen: list[str] = []
        self._listeners: list[UpdateListener] = []
        self._store: Store[StoredData] = Store(
            hass, STORAGE_VERSION, storage_key(entry_id)
        )

    @property
    def processed_count(self) -> int:
        """Return how many recent emails are remembered for deduplication."""
        return len(self._seen)

    async def async_load(self) -> None:
        """Restore the last update and the already processed emails."""
        if (data := await self._store.async_load()) is None:
            return
        self._seen = list(data.get("seen", []))
        if last := data.get("last_update"):
            self.last_update = DeliveryUpdate.from_dict(last)

    @callback
    def async_start(self) -> CALLBACK_TYPE:
        """Start listening for IMAP events; returns the stop callback."""
        return self.hass.bus.async_listen(
            EVENT_IMAP_CONTENT,
            self._async_handle_imap_event,
            event_filter=self._event_filter,
        )

    @callback
    def async_add_listener(self, listener: UpdateListener) -> CALLBACK_TYPE:
        """Register a listener for new updates; returns the remove callback."""
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    @callback
    def _event_filter(self, data: Mapping[str, Any]) -> bool:
        """Cheaply drop events from other mailboxes or senders."""
        if self.imap_entry_id and data.get("entry_id") != self.imap_entry_id:
            return False
        if data.get("initial") is False:
            # The IMAP integration re-sends the last message; already handled.
            return False
        return self.options.sender_matches(str(data.get("sender", "")))

    async def _async_handle_imap_event(self, event: Event[Mapping[str, Any]]) -> None:
        """Classify a Walmart email and publish the result."""
        data = event.data
        subject = str(data.get("subject", ""))
        text = data.get("text")
        update = classify(
            subject, self.options, text if isinstance(text, str) else None
        )
        if update is None:
            LOGGER.debug("Ignoring Walmart email that is not a status: %s", subject)
            return

        now = dt_util.utcnow()
        received = _parse_date(data.get("date")) or now
        fingerprint = f"{received.isoformat()}|{subject}"
        if fingerprint in self._seen:
            LOGGER.debug("Walmart email already processed: %s", subject)
            return
        self._seen = [*self._seen, fingerprint][-MAX_SEEN:]

        previous = self.last_update
        if previous and previous.received and received < previous.received:
            LOGGER.debug(
                "Ignoring Walmart email older than current status: %s", subject
            )
            await self._async_save()
            return

        update = replace(update, received=received)
        self.last_update = update
        await self._async_save()

        fresh = now - received <= timedelta(hours=self.options.max_age_hours)
        if fresh:
            self.hass.bus.async_fire(
                EVENT_DELIVERY_STATUS_CHANGED,
                {
                    "config_entry_id": self.entry_id,
                    "status": update.status.value,
                    "previous_status": previous.status.value if previous else None,
                    "subject": update.subject,
                    "items": update.items,
                    "eta": update.eta,
                    "received": received.isoformat(),
                    "announcement": update.announcement,
                },
            )
        else:
            LOGGER.debug("Walmart email too old to announce: %s", subject)
        for listener in list(self._listeners):
            listener(update, fresh)

    async def _async_save(self) -> None:
        await self._store.async_save(
            StoredData(
                last_update=self.last_update.as_dict() if self.last_update else None,
                seen=self._seen,
            )
        )


def storage_key(entry_id: str) -> str:
    """Return the storage key of a config entry's delivery tracker."""
    return f"{DOMAIN}.{entry_id}.delivery"
