"""Constants shared by every Walmart feature."""

from __future__ import annotations

import logging
from typing import Final

DOMAIN: Final = "walmart"
NAME: Final = "Walmart"
LOGGER: Final = logging.getLogger(__package__)

# Core IMAP integration (https://www.home-assistant.io/integrations/imap).
IMAP_DOMAIN: Final = "imap"
EVENT_IMAP_CONTENT: Final = "imap_content"

CONF_IMAP_ENTRY_ID: Final = "imap_entry_id"
