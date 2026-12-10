import pytest

from shopcart import Cart


def test_empty_cart_total_is_zero():
    assert Cart().total() == 0


def test_add_single_item():
    cart = Cart()
    cart.add_item("MUG")
    assert cart.items == {"MUG": 1}
    assert cart.subtotal() == 1200


def test_add_same_item_twice_increments_quantity():
    cart = Cart()
    cart.add_item("MUG")
    cart.add_item("MUG", 2)
    assert cart.items == {"MUG": 3}


def test_remove_item_decrements_then_deletes():
    cart = Cart()
    cart.add_item("CAP", 2)
    cart.remove_item("CAP")
    assert cart.items == {"CAP": 1}
    cart.remove_item("CAP")
    assert cart.items == {}


def test_unknown_sku_raises():
    with pytest.raises(ValueError):
        Cart().add_item("NOPE")


def test_invalid_code_raises():
    with pytest.raises(ValueError):
        Cart().apply_code("FREESTUFF")


def test_total_includes_tax():
    cart = Cart()
    cart.add_item("TEE")
    assert cart.total() == 2759  # 2000 + 8% tax + $5.99 shipping (subtotal under $50.00 threshold)


def test_percent_discount():
    cart = Cart()
    cart.add_item("MUG", 2)
    cart.apply_code("SAVE10")
    assert cart.total() == 2932  # (2400 - 10%) + 8% tax + $5.99 shipping (subtotal under $50.00 threshold)


def test_fixed_discount_applied_before_tax():
    cart = Cart()
    cart.add_item("TEE")
    cart.add_item("TEE")
    cart.apply_code("TENOFF")
    assert cart.total() == 3839  # (4000 - 1000) + 8% tax + $5.99 shipping (subtotal under $50.00 threshold)


def test_free_shipping_at_or_above_threshold():
    cart = Cart()
    cart.add_item("TEE", 3)  # subtotal 6000 ($60.00 >= $50.00)
    assert cart.total() == 6480  # 6000 + 8% tax + $0.00 shipping (free shipping)


def test_free_shipping_with_discount():
    cart = Cart()
    cart.add_item("TEE", 3)  # subtotal 6000
    cart.apply_code("SAVE10")  # discounted subtotal 5400 ($54.00 >= $50.00)
    assert cart.total() == 5832  # (6000 - 10%) + 8% tax + $0.00 shipping (free shipping)


def test_shipping_fee_below_threshold():
    cart = Cart()
    cart.add_item("MUG", 3)  # subtotal 3600 (< $50.00)
    assert cart.total() == 4487  # (3600 + 8% tax [3888]) + 599 shipping = 4487
