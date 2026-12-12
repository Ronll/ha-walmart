"""Pure, Home Assistant independent classification of Walmart email subjects."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
import re
from typing import Any, Self

from .const import (
    ANNOUNCEMENTS,
    CONF_IGNORE_KEYWORDS,
    CONF_MAX_AGE_HOURS,
    CONF_SENDERS,
    DEFAULT_IGNORE_KEYWORDS,
    DEFAULT_KEYWORDS,
    DEFAULT_MAX_AGE_HOURS,
    DEFAULT_SENDERS,
    STATUS_PRIORITY,
    DeliveryStatus,
    keywords_option,
)

_HEADLINE_SEPARATOR = ": "
_ETA_RE = re.compile(r"\barriv(?:ing|es)\s+(?P<eta>.+)$", re.IGNORECASE)
# Walmart summarises items as "First item name... + 10 items" or
# "First item name... and 1 other item".
_ITEMS_RE = re.compile(
    r"(?P<items>[^\n]{2,160}?\.{3}\s*(?:\+\s*\d+\s+items?|and\s+\d+\s+other\s+items?))",
    re.IGNORECASE,
)
_SENTENCE_END_RE = re.compile(r"[!?.]\s+(?=[A-Z0-9])")
_MAX_ITEMS_LENGTH = 160
# Typographic single quotes (U+2018, U+2019) become ASCII apostrophes.
_QUOTES = str.maketrans({0x2018: "'", 0x2019: "'"})


def normalize(text: str) -> str:
    """Lower-case text, fold typographic quotes and collapse whitespace."""
    folded = text.translate(_QUOTES)
    return " ".join(folded.split()).casefold()


def clean_list(values: object) -> tuple[str, ...]:
    """Normalise a user supplied list (or comma separated string) of keywords."""
    items: Iterable[object]
    if isinstance(values, str):
        items = values.split(",")
    elif isinstance(values, Iterable):
        items = values
    else:
        items = ()
    result: list[str] = []
    for value in items:
        if (item := normalize(str(value))) and item not in result:
            result.append(item)
    return tuple(result)


@dataclass(frozen=True, slots=True)
class DeliveryOptions:
    """User adjustable delivery settings (stored in the config entry options)."""

    senders: tuple[str, ...] = DEFAULT_SENDERS
    keywords: Mapping[DeliveryStatus, tuple[str, ...]] = field(
        default_factory=lambda: dict(DEFAULT_KEYWORDS)
    )
    ignore_keywords: tuple[str, ...] = DEFAULT_IGNORE_KEYWORDS
    max_age_hours: float = DEFAULT_MAX_AGE_HOURS

    @classmethod
    def from_mapping(cls, options: Mapping[str, Any]) -> Self:
        """Build options from config entry options, falling back to defaults."""
        keywords = {
            status: (
                clean_list(options[keywords_option(status)])
                if keywords_option(status) in options
                else DEFAULT_KEYWORDS[status]
            )
            for status in DeliveryStatus
        }
        return cls(
            senders=clean_list(options.get(CONF_SENDERS, DEFAULT_SENDERS)),
            keywords=keywords,
            ignore_keywords=clean_list(
                options.get(CONF_IGNORE_KEYWORDS, DEFAULT_IGNORE_KEYWORDS)
            ),
            max_age_hours=float(options.get(CONF_MAX_AGE_HOURS, DEFAULT_MAX_AGE_HOURS)),
        )

    def as_mapping(self) -> dict[str, Any]:
        """Serialise to config entry options."""
        return {
            CONF_SENDERS: list(self.senders),
            CONF_IGNORE_KEYWORDS: list(self.ignore_keywords),
            CONF_MAX_AGE_HOURS: self.max_age_hours,
            **{
                keywords_option(status): list(self.keywords[status])
                for status in DeliveryStatus
            },
        }

    def sender_matches(self, sender: str) -> bool:
        """Return True if the sender address is one of the configured senders.

        An entry with an ``@`` must match exactly; an entry without one is a
        domain and matches that domain and its sub-domains.
        """
        address = normalize(sender)
        domain = address.rpartition("@")[2]
        for allowed in self.senders:
            if "@" in allowed:
                if address == allowed:
                    return True
            elif domain == allowed or domain.endswith(f".{allowed}"):
                return True
        return False


@dataclass(frozen=True, slots=True)
class DeliveryUpdate:
    """A classified Walmart delivery email."""

    status: DeliveryStatus
    subject: str
    items: str | None = None
    eta: str | None = None
    received: datetime | None = None

    @property
    def announcement(self) -> str:
        """Return a short sentence suitable for text-to-speech."""
        eta = f" {self.eta}" if self.eta else ""
        return ANNOUNCEMENTS[self.status].format(eta=eta)

    def as_dict(self) -> dict[str, Any]:
        """Serialise to JSON compatible data."""
        return {
            "status": self.status.value,
            "subject": self.subject,
            "items": self.items,
            "eta": self.eta,
            "received": self.received.isoformat() if self.received else None,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        """Deserialise data produced by :meth:`as_dict`."""
        received = data.get("received")
        return cls(
            status=DeliveryStatus(data["status"]),
            subject=data["subject"],
            items=data.get("items"),
            eta=data.get("eta"),
            received=datetime.fromisoformat(received) if received else None,
        )


def _extract_items(rest: str, text: str | None) -> str | None:
    """Return the item summary from the subject remainder or the email text."""
    if rest:
        return rest.strip().strip("[]").strip()[:_MAX_ITEMS_LENGTH] or None
    if text and (match := _ITEMS_RE.search(text)):
        items = _SENTENCE_END_RE.split(match["items"])[-1]
        return " ".join(items.split())
    return None


def classify(
    subject: str, options: DeliveryOptions, text: str | None = None
) -> DeliveryUpdate | None:
    """Classify a Walmart email subject, or return None if it is not a status.

    Keywords are only matched against the subject headline (everything before
    the first ``": "``) so that product names can never trigger a status.
    """
    headline, _, rest = subject.partition(_HEADLINE_SEPARATOR)
    normalized = normalize(headline)
    if not normalized or any(word in normalized for word in options.ignore_keywords):
        return None
    for status in STATUS_PRIORITY:
        if any(word in normalized for word in options.keywords.get(status, ())):
            eta_match = _ETA_RE.search(" ".join(headline.split()))
            return DeliveryUpdate(
                status=status,
                subject=subject.strip(),
                items=_extract_items(rest, text),
                eta=eta_match["eta"].strip() if eta_match else None,
            )
    return None
