"""Tests for the pure add-to-cart link builder."""

import pytest

from custom_components.walmart.cart import CartItem, DuplicateItemError, build_cart_link


def test_single_item_default_quantity() -> None:
    """The quantity defaults to 1 and is always written out."""
    assert (
        build_cart_link([CartItem("10450114")])
        == "https://www.walmart.com/sc/cart/addToCart?items=10450114_1"
    )


def test_several_items_keep_order() -> None:
    """Items are joined with commas in the order given."""
    assert build_cart_link(
        [CartItem("10450114", 2), CartItem("10315355"), CartItem("42", 12)]
    ) == ("https://www.walmart.com/sc/cart/addToCart?items=10450114_2,10315355_1,42_12")


def test_accepts_any_iterable() -> None:
    """A generator works as well as a list."""
    assert build_cart_link(CartItem(str(i)) for i in (1, 2)).endswith("items=1_1,2_1")


def test_duplicate_item_rejected() -> None:
    """Walmart does not document how repeated IDs combine, so they are refused."""
    with pytest.raises(DuplicateItemError) as err:
        build_cart_link([CartItem("1"), CartItem("2"), CartItem("1", 3)])
    assert err.value.item_id == "1"
    assert "listed more than once" in str(err.value)


def test_no_items_rejected() -> None:
    """An empty link would add nothing."""
    with pytest.raises(ValueError, match="at least one item"):
        build_cart_link([])
