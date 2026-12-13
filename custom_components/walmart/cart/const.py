"""Constants of the cart link feature."""

from typing import Final

SERVICE_CREATE_CART_LINK: Final = "create_cart_link"

ATTR_ITEMS: Final = "items"
ATTR_ITEM_ID: Final = "item_id"
ATTR_QUANTITY: Final = "quantity"
ATTR_URL: Final = "url"

# Walmart's documented add-to-cart URL (https://walmart.io/docs/atc/v1/add-to-cart).
# Keep the format in one place so a change on Walmart's side is a one-line fix.
ADD_TO_CART_URL: Final = "https://www.walmart.com/sc/cart/addToCart"

# Walmart item IDs (usItemId, the number in a product page URL) are numeric.
ITEM_ID_PATTERN: Final = r"^[0-9]{1,20}$"
# The cap of one link builder (taken from Walmart's affiliate cart page,
# meta.maxItemsInOrder); longer links are rejected instead of being cut short
# silently by Walmart.
MAX_ITEMS: Final = 12
MAX_QUANTITY: Final = 99
