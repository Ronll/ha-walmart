"""Config flow for Walmart."""

from typing import Any, override

import probatio

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    ConfigEntrySelector,
    ConfigEntrySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
)

from .const import CONF_IMAP_ENTRY_ID, DOMAIN, IMAP_DOMAIN, NAME
from .delivery import DeliveryOptions, DeliveryStatus
from .delivery.classifier import clean_list
from .delivery.const import (
    CONF_IGNORE_KEYWORDS,
    CONF_MAX_AGE_HOURS,
    CONF_SENDERS,
    keywords_option,
)
from .models import WalmartConfigEntry

ALL_MAILBOXES = "all"
_LIST_SELECTOR = TextSelector(TextSelectorConfig(multiple=True))
_LIST_OPTIONS = (
    CONF_SENDERS,
    *(keywords_option(status) for status in DeliveryStatus),
    CONF_IGNORE_KEYWORDS,
)

_LIST_FIELDS: dict[probatio.Optional, TextSelector] = {
    probatio.Optional(key, default=[]): _LIST_SELECTOR for key in _LIST_OPTIONS
}
OPTIONS_SCHEMA = probatio.Schema(
    {
        **_LIST_FIELDS,
        probatio.Required(CONF_MAX_AGE_HOURS): NumberSelector(
            NumberSelectorConfig(
                min=1,
                max=168,
                step=1,
                mode=NumberSelectorMode.BOX,
                unit_of_measurement="h",
            )
        ),
    }
)


class WalmartConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Walmart."""

    # Bump VERSION for breaking and MINOR_VERSION for additive changes to the
    # entry data or options, and migrate in __init__.async_migrate_entry.
    VERSION = 1
    MINOR_VERSION = 1

    @override
    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pick which core IMAP mailbox carries the Walmart emails."""
        imap_entries = self.hass.config_entries.async_entries(IMAP_DOMAIN)
        if not imap_entries:
            return self.async_abort(reason="imap_not_configured")

        if user_input is not None:
            imap_entry_id: str | None = user_input.get(CONF_IMAP_ENTRY_ID)
            await self.async_set_unique_id(imap_entry_id or ALL_MAILBOXES)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=self._title(imap_entry_id),
                data={CONF_IMAP_ENTRY_ID: imap_entry_id},
                options=DeliveryOptions().as_mapping(),
            )

        return self.async_show_form(
            step_id="user", data_schema=self._mailbox_schema(imap_entries)
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Point an existing entry at another IMAP mailbox."""
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            imap_entry_id: str | None = user_input.get(CONF_IMAP_ENTRY_ID)
            unique_id = imap_entry_id or ALL_MAILBOXES
            if any(
                other.unique_id == unique_id and other.entry_id != entry.entry_id
                for other in self._async_current_entries(include_ignore=False)
            ):
                return self.async_abort(reason="already_configured")
            return self.async_update_reload_and_abort(
                entry,
                unique_id=unique_id,
                title=self._title(imap_entry_id),
                data={CONF_IMAP_ENTRY_ID: imap_entry_id},
            )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                self._mailbox_schema([]), entry.data
            ),
        )

    def _title(self, imap_entry_id: str | None) -> str:
        """Return the entry title for the chosen IMAP mailbox."""
        imap_entry = (
            self.hass.config_entries.async_get_entry(imap_entry_id)
            if imap_entry_id
            else None
        )
        return f"{NAME} ({imap_entry.title})" if imap_entry else NAME

    def _mailbox_schema(self, imap_entries: list[ConfigEntry]) -> probatio.Schema:
        """Return the mailbox form, suggesting the only IMAP entry if there is one."""
        schema = probatio.Schema(
            {
                probatio.Optional(CONF_IMAP_ENTRY_ID): ConfigEntrySelector(
                    ConfigEntrySelectorConfig(integration=IMAP_DOMAIN)
                )
            }
        )
        if len(imap_entries) == 1:
            schema = self.add_suggested_values_to_schema(
                schema, {CONF_IMAP_ENTRY_ID: imap_entries[0].entry_id}
            )
        return schema

    @override
    @staticmethod
    @callback
    def async_get_options_flow(config_entry: WalmartConfigEntry) -> WalmartOptionsFlow:
        """Return the options flow."""
        return WalmartOptionsFlow()


class WalmartOptionsFlow(OptionsFlowWithReload):
    """Adjust senders, subject keywords and announcement age."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        errors: dict[str, str] = {}
        if user_input is not None:
            options: dict[str, Any] = {
                key: list(clean_list(user_input.get(key, []))) for key in _LIST_OPTIONS
            }
            options[CONF_MAX_AGE_HOURS] = user_input[CONF_MAX_AGE_HOURS]
            if not options[CONF_SENDERS]:
                errors[CONF_SENDERS] = "no_senders"
            else:
                return self.async_create_entry(data=options)

        current = DeliveryOptions.from_mapping(self.config_entry.options).as_mapping()
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                OPTIONS_SCHEMA, user_input or current
            ),
            errors=errors,
        )
