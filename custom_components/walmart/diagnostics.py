"""Diagnostics for Walmart."""

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .delivery.const import CONF_SENDERS
from .models import WalmartConfigEntry

# Subjects and item summaries can contain names, addresses or order details,
# and custom senders can be personal addresses. Users post diagnostics in
# public issues, so none of them are included.
TO_REDACT = {CONF_SENDERS, "subject", "items"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,  # noqa: ARG001
    entry: WalmartConfigEntry,
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    delivery = entry.runtime_data.delivery
    last_update = delivery.last_update
    return async_redact_data(
        {
            "entry": {
                "version": entry.version,
                "minor_version": entry.minor_version,
                "data": dict(entry.data),
                "options": dict(entry.options),
            },
            "delivery": {
                "listens_to_all_mailboxes": delivery.imap_entry_id is None,
                "processed_emails": delivery.processed_count,
                "last_update": last_update.as_dict() if last_update else None,
                "announcement": last_update.announcement if last_update else None,
            },
        },
        TO_REDACT,
    )
