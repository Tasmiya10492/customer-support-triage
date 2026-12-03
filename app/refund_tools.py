import os
from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row
from pydantic import BaseModel

# Load the local database and refund approval settings.
load_dotenv(".env")
DATABASE_URL = os.environ["DATABASE_URL"]
REFUND_APPROVAL_LIMIT = Decimal(os.getenv("REFUND_APPROVAL_LIMIT", "5000"))

REFUND_WINDOW_DAYS = 30


class RefundEligibility(BaseModel):
    """Structured result of the deterministic refund policy check."""

    order_id: str
    eligible: bool
    reason: str
    amount: Decimal
    requires_lead_approval: bool
    approval_status: Literal["not_required", "support_lead_required"]


def check_refund_eligibility(
    order_id: str,
    customer_id: str,
) -> RefundEligibility | None:
    """Check refund eligibility using database records and POC policy rules."""

    if not order_id.strip() or not customer_id.strip():
        raise ValueError("Order ID and customer ID are required.")

    sql = """
        SELECT
            order_id,
            order_status,
            total_amount,
            item_condition,
            delivered_at
        FROM orders
        WHERE order_id = %s
          AND customer_id = %s;
    """

    # Retrieve only an order owned by the supplied customer.
    with psycopg.connect(
        DATABASE_URL,
        connect_timeout=5,
        row_factory=dict_row,
    ) as conn:
        order = conn.execute(sql, (order_id, customer_id)).fetchone()

    if order is None:
        return None

    amount = order["total_amount"]

    # Apply business rules in Python, never through an LLM decision.
    if order["order_status"] not in {"delivered", "returned"}:
        return RefundEligibility(
            order_id=order_id,
            eligible=False,
            reason="Only delivered or returned orders can be considered.",
            amount=amount,
            requires_lead_approval=False,
            approval_status="not_required",
        )

    if order["delivered_at"] is None:
        return RefundEligibility(
            order_id=order_id,
            eligible=False,
            reason="A delivery date is required to check the refund window.",
            amount=amount,
            requires_lead_approval=False,
            approval_status="not_required",
        )

    # Normalize timestamps before calculating the refund window.
    delivered_at = order["delivered_at"]
    if delivered_at.tzinfo is None:
        delivered_at = delivered_at.replace(tzinfo=UTC)

    age_days = (datetime.now(UTC) - delivered_at).total_seconds() / 86400

    if age_days > REFUND_WINDOW_DAYS:
        return RefundEligibility(
            order_id=order_id,
            eligible=False,
            reason=f"The {REFUND_WINDOW_DAYS}-day refund window has expired.",
            amount=amount,
            requires_lead_approval=False,
            approval_status="not_required",
        )

    if order["item_condition"] == "damaged":
        return RefundEligibility(
            order_id=order_id,
            eligible=False,
            reason="Damaged items require manual support review.",
            amount=amount,
            requires_lead_approval=False,
            approval_status="not_required",
        )

    if order["item_condition"] not in {"new", "opened"}:
        return RefundEligibility(
            order_id=order_id,
            eligible=False,
            reason="The item condition does not meet the refund policy.",
            amount=amount,
            requires_lead_approval=False,
            approval_status="not_required",
        )

    # Refunds above the configured threshold require lead approval.
    requires_approval = amount > REFUND_APPROVAL_LIMIT

    return RefundEligibility(
        order_id=order_id,
        eligible=True,
        reason="Order meets the standard refund eligibility checks.",
        amount=amount,
        requires_lead_approval=requires_approval,
        approval_status=(
            "support_lead_required" if requires_approval else "not_required"
        ),
    )
