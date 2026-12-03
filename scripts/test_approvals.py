"""One-time integration tests for the human approval workflow."""

import os
from decimal import Decimal

import psycopg
from dotenv import load_dotenv

from app.approval import decide_approval, request_approval

load_dotenv(".env")
DATABASE_URL = os.environ["DATABASE_URL"]


def expect_permission_error(function, description):
    """Pass only when the attempted action is correctly denied."""
    try:
        function()
    except PermissionError as exc:
        print(f"PASS: {description}: {exc}")
    else:
        raise AssertionError(f"Expected PermissionError: {description}")


def main():
    # These dedicated tickets must have no previous approvals.
    test_tickets = ["TKT002", "TKT003"]

    with psycopg.connect(DATABASE_URL) as conn:
        existing = conn.execute(
            """
            SELECT ticket_id, COUNT(*)
            FROM approvals
            WHERE ticket_id = ANY(%s)
            GROUP BY ticket_id;
            """,
            (test_tickets,),
        ).fetchall()

    if existing:
        raise RuntimeError(
            "Test tickets already have approval records. "
            "Choose unused tickets before running this one-time test."
        )

    print("\nTEST 1: Reply approval and self-approval prevention")

    reply = request_approval(
        ticket_id="TKT002",
        action_type="send_reply",
        requested_by="AGENT001",
        action_payload={"test": True, "draft_reply": "Test reply."},
    )
    print(f"Created reply approval: {reply.approval_id}")

    expect_permission_error(
        lambda: decide_approval(
            reply.approval_id,
            "AGENT001",
            "approved",
            "Attempted self-approval.",
        ),
        "Requester cannot approve their own request",
    )

    approved_reply = decide_approval(
        reply.approval_id,
        "AGENT002",
        "approved",
        "Reviewed test reply; content is acceptable.",
    )
    assert approved_reply.approval_status == "approved"
    print("PASS: Another support agent approved the reply.")

    print("\nTEST 2: High-value refund requires a support lead")

    refund = request_approval(
        ticket_id="TKT002",
        action_type="refund",
        requested_by="AGENT001",
        amount=Decimal("6000.00"),
        action_payload={"test": True, "order_id": "TEST-ORDER"},
    )
    print(f"Created refund approval: {refund.approval_id}")

    expect_permission_error(
        lambda: decide_approval(
            refund.approval_id,
            "AGENT002",
            "approved",
            "Attempted support-agent approval of high-value refund.",
        ),
        "Support agent cannot approve refund above ₹5,000",
    )

    approved_refund = decide_approval(
        refund.approval_id,
        "LEAD001",
        "approved",
        "Support lead reviewed and approved the test request.",
    )
    assert approved_refund.approval_status == "approved"
    print("PASS: Support lead approved the high-value refund.")

    print("\nTEST 3: Rejection records the human decision")

    rejected = request_approval(
        ticket_id="TKT003",
        action_type="send_reply",
        requested_by="AGENT001",
        action_payload={"test": True, "draft_reply": "Another test reply."},
    )
    print(f"Created rejection-test approval: {rejected.approval_id}")

    rejected_record = decide_approval(
        rejected.approval_id,
        "AGENT002",
        "rejected",
        "Test rejection: reply needs correction.",
    )
    assert rejected_record.approval_status == "rejected"
    assert rejected_record.decided_by == "AGENT002"
    assert rejected_record.decision_reason == (
        "Test rejection: reply needs correction."
    )
    print("PASS: Rejection status, reviewer, and reason were recorded.")

    print("\nAll approval workflow tests passed.")
    print("Original demonstration approval TKT001 was not modified.")


if __name__ == "__main__":
    main()
