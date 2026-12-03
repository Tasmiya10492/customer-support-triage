import pytest

from app.order_tools import get_order


def test_get_order_returns_owned_order():
    """An authenticated customer can retrieve their own order."""
    order = get_order("10234", "CUST001")

    assert order is not None
    assert order.order_id == "10234"
    assert order.customer_id == "CUST001"
    assert order.order_status == "shipped"


def test_get_order_blocks_another_customers_order():
    """A customer must not retrieve another customer's order."""
    order = get_order("10234", "CUST002")

    assert order is None


@pytest.mark.parametrize(
    ("order_id", "customer_id"),
    [
        ("", "CUST001"),
        ("10234", ""),
        ("   ", "CUST001"),
    ],
)
def test_get_order_rejects_empty_identifiers(order_id, customer_id):
    """Missing identifiers must be rejected before database access."""
    with pytest.raises(ValueError):
        get_order(order_id, customer_id)
