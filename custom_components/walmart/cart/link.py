"""Build Walmart add-to-cart links.

Pure functions without Home Assistant imports, so they stay trivially testable.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from urllib.parse import urlencode

from .const import ADD_TO_CART_URL


@dataclass(frozen=True, slots=True)
class CartItem:
    """One line of a cart link: a Walmart item ID and a quantity."""

    item_id: str
    quantity: int = 1


class DuplicateItemError(ValueError):
    """The same item ID appears more than once."""

    def __init__(self, item_id: str) -> None:
        """Initialise the error."""
        super().__init__(f"Item {item_id} is listed more than once")
        self.item_id = item_id


def build_cart_link(items: Iterable[CartItem]) -> str:
    """Return the add-to-cart URL for the items, in the given order.

    The link only adds to the cart once a person opens it in a browser. It adds
    on top of any quantity already in that cart instead of setting it.

    Raises:
        DuplicateItemError: an item ID is listed twice. Walmart does not
            document how repeated IDs combine, so they are rejected.
        ValueError: there are no items.
    """
    seen: set[str] = set()
    parts: list[str] = []
    for item in items:
        if item.item_id in seen:
            raise DuplicateItemError(item.item_id)
        seen.add(item.item_id)
        parts.append(f"{item.item_id}_{item.quantity}")
    if not parts:
        msg = "A cart link needs at least one item"
        raise ValueError(msg)
    return f"{ADD_TO_CART_URL}?{urlencode({'items': ','.join(parts)}, safe=',')}"
