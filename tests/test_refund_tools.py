from app.refund_tools import check_refund_eligibility


def test_shipped_order_is_not_refund_eligible():
    """An order must be delivered or returned before refund checks pass."""
    result = check_refund_eligibility("10234", "CUST001")

    assert result is not None
    assert result.eligible is False
    assert "delivered or returned" in result.reason


def test_expired_refund_window_is_rejected():
    """An order outside the 30-day window must not qualify."""
    result = check_refund_eligibility("10267", "CUST004")

    assert result is not None
    assert result.eligible is False
    assert "30-day refund window has expired" in result.reason


def test_high_value_refund_requires_lead_approval():
    """An eligible refund above ₹5,000 requires a support lead."""
    result = check_refund_eligibility("10282", "CUST009")

    assert result is not None
    assert result.eligible is True
    assert result.amount > 5000
    assert result.requires_lead_approval is True
    assert result.approval_status == "support_lead_required"


def test_refund_lookup_blocks_another_customers_order():
    """Refund eligibility must not reveal another customer's order."""
    result = check_refund_eligibility("10234", "CUST002")

    assert result is None
