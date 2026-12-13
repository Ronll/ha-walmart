"""Tests for the walmart.create_cart_link action."""

from typing import Any

import probatio
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.walmart.cart.const import (
    MAX_ITEMS,
    SERVICE_CREATE_CART_LINK,
)
from custom_components.walmart.const import DOMAIN
from homeassistant.core import HomeAssistant, ServiceResponse
from homeassistant.exceptions import ServiceValidationError

URL = "https://www.walmart.com/sc/cart/addToCart?items="


async def _call(hass: HomeAssistant, items: Any) -> ServiceResponse:
    return await hass.services.async_call(
        DOMAIN,
        SERVICE_CREATE_CART_LINK,
        {"items": items},
        blocking=True,
        return_response=True,
    )


@pytest.mark.usefixtures("setup_integration")
async def test_create_cart_link(hass: HomeAssistant) -> None:
    """The action returns the add-to-cart URL as response data."""
    response = await _call(
        hass,
        [
            {"item_id": "10450114", "quantity": 2},
            {"item_id": 10315355},  # numbers from templates are accepted
            {"item_id": " 42 ", "quantity": "3"},
        ],
    )
    assert response == {"url": f"{URL}10450114_2,10315355_1,42_3"}


@pytest.mark.usefixtures("setup_integration")
async def test_maximum_items(hass: HomeAssistant) -> None:
    """Exactly MAX_ITEMS items are allowed."""
    response = await _call(hass, [{"item_id": str(i)} for i in range(MAX_ITEMS)])
    assert response is not None
    assert str(response["url"]).count(",") == MAX_ITEMS - 1


@pytest.mark.usefixtures("setup_integration")
@pytest.mark.parametrize(
    "items",
    [
        pytest.param([], id="no items"),
        pytest.param("10450114", id="not a list"),
        pytest.param([{"quantity": 1}], id="missing item id"),
        pytest.param([{"item_id": "abc"}], id="non-numeric item id"),
        pytest.param([{"item_id": "1" * 21}], id="item id too long"),
        pytest.param([{"item_id": ""}], id="empty item id"),
        pytest.param([{"item_id": "1", "quantity": 0}], id="quantity 0"),
        pytest.param([{"item_id": "1", "quantity": 100}], id="quantity 100"),
        pytest.param([{"item_id": "1", "quantity": "two"}], id="quantity text"),
        pytest.param([{"item_id": "1", "price": 3}], id="unknown key"),
        pytest.param(
            [{"item_id": str(i)} for i in range(MAX_ITEMS + 1)], id="too many items"
        ),
    ],
)
async def test_invalid_input(hass: HomeAssistant, items: Any) -> None:
    """Invalid input is rejected by the schema before a link is built."""
    with pytest.raises(probatio.Invalid):
        await _call(hass, items)


@pytest.mark.usefixtures("setup_integration")
async def test_duplicate_item(hass: HomeAssistant) -> None:
    """A repeated item ID raises a translated validation error."""
    with pytest.raises(ServiceValidationError) as err:
        await _call(hass, [{"item_id": "7"}, {"item_id": "7", "quantity": 2}])
    assert err.value.translation_domain == DOMAIN
    assert err.value.translation_key == "duplicate_item"
    assert err.value.translation_placeholders == {"item_id": "7"}
    assert str(err.value) == (
        "Item 7 is listed more than once. List each item once with the total quantity"
    )


async def test_response_required(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    """The action only returns data, so callers must ask for the response."""
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            SERVICE_CREATE_CART_LINK,
            {"items": [{"item_id": "1"}]},
            blocking=True,
        )


async def test_action_stays_after_unload(
    hass: HomeAssistant, setup_integration: MockConfigEntry
) -> None:
    """Actions belong to the integration, not to a config entry."""
    assert await hass.config_entries.async_unload(setup_integration.entry_id)
    await hass.async_block_till_done()
    assert hass.services.has_service(DOMAIN, SERVICE_CREATE_CART_LINK)
    assert await _call(hass, [{"item_id": "1"}]) == {"url": f"{URL}1_1"}
