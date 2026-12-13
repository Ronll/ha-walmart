"""The walmart.create_cart_link action."""

import probatio

from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv

from ..const import DOMAIN
from .const import (
    ATTR_ITEM_ID,
    ATTR_ITEMS,
    ATTR_QUANTITY,
    ATTR_URL,
    ITEM_ID_PATTERN,
    MAX_ITEMS,
    MAX_QUANTITY,
    SERVICE_CREATE_CART_LINK,
)
from .link import CartItem, DuplicateItemError, build_cart_link

ITEM_SCHEMA = probatio.Schema(
    {
        probatio.Required(ATTR_ITEM_ID): probatio.All(
            cv.string, probatio.Strip, probatio.Match(ITEM_ID_PATTERN)
        ),
        probatio.Optional(ATTR_QUANTITY, default=1): probatio.All(
            probatio.Coerce(int), probatio.Range(min=1, max=MAX_QUANTITY)
        ),
    }
)

CREATE_CART_LINK_SCHEMA = probatio.Schema(
    {
        probatio.Required(ATTR_ITEMS): probatio.All(
            [ITEM_SCHEMA], probatio.Length(min=1, max=MAX_ITEMS)
        ),
    }
)


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the cart link action."""
    hass.services.async_register(
        DOMAIN,
        SERVICE_CREATE_CART_LINK,
        _async_create_cart_link,
        schema=CREATE_CART_LINK_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )


@callback
def _async_create_cart_link(call: ServiceCall) -> ServiceResponse:
    """Return the add-to-cart URL for the requested items."""
    items = [
        CartItem(item[ATTR_ITEM_ID], item[ATTR_QUANTITY])
        for item in call.data[ATTR_ITEMS]
    ]
    try:
        url = build_cart_link(items)
    except DuplicateItemError as err:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="duplicate_item",
            translation_placeholders={ATTR_ITEM_ID: err.item_id},
        ) from err
    return {ATTR_URL: url}
