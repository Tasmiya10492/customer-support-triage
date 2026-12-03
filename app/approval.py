import os
from decimal import Decimal
from typing import Literal

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from pydantic import BaseModel

load_dotenv(".env")

DATABASE_URL = os.environ["DATABASE_URL"]
REFUND_APPROVAL_LIMIT = Decimal(os.getenv("REFUND_APPROVAL_LIMIT", "5000"))


class ApprovalRecord(BaseModel):
    approval_id: int
    ticket_id: str
    action_type: Literal["send_reply", "refund"]
    approval_status: Literal["pending", "approved", "rejected"]
    requested_by: str
    decided_by: str | None
    amount: Decimal | None
    decision_reason: str | None
    action_payload: dict


def request_approval(
    ticket_id: str,
    action_type: Literal["send_reply", "refund"],
    requested_by: str,
    action_payload: dict,
    amount: Decimal | None = None,
) -> ApprovalRecord:
    """Create an approval request for the agent assigned to a ticket."""

    if not ticket_id.strip() or not requested_by.strip():
        raise ValueError("Ticket ID and requester ID are required.")

    if action_type == "refund":
        if amount is None or amount <= 0:
            raise ValueError("A refund request must have a positive amount.")
    elif amount is not None:
        raise ValueError("A send-reply request must not have an amount.")

    with psycopg.connect(DATABASE_URL, connect_timeout=5, row_factory=dict_row) as conn:
        # Only an active support agent assigned to the ticket can request an action.
        assignment = conn.execute(
            """
            SELECT u.user_id, u.user_role
            FROM tickets AS t
            JOIN users AS u ON u.user_id = t.assigned_agent_id
            WHERE t.ticket_id = %s
              AND t.assigned_agent_id = %s
              AND u.active = TRUE;
            """,
            (ticket_id, requested_by),
        ).fetchone()

        if assignment is None or assignment["user_role"] != "support_agent":
            raise PermissionError(
                "Only the active support agent assigned to this ticket "
                "can request approval."
            )

        # Reuse an existing pending request instead of creating a duplicate.
        existing = conn.execute(
            """
            SELECT *
            FROM approvals
            WHERE ticket_id = %s
              AND action_type = %s
              AND approval_status = 'pending'
            ORDER BY requested_at DESC
            LIMIT 1;
            """,
            (ticket_id, action_type),
        ).fetchone()

        if existing is not None:
            return ApprovalRecord.model_validate(dict(existing))

        row = conn.execute(
            """
            INSERT INTO approvals (
                ticket_id,
                action_type,
                requested_by,
                amount,
                action_payload
            )
            VALUES (%s, %s, %s, %s, %s)
            RETURNING *;
            """,
            (
                ticket_id,
                action_type,
                requested_by,
                amount,
                Jsonb(action_payload),
            ),
        ).fetchone()

        # Record who requested the action in the same transaction.
        conn.execute(
            """
            INSERT INTO audit_events (
                actor_user_id, event_type, ticket_id, details
            )
            VALUES (%s, %s, %s, %s);
            """,
            (
                requested_by,
                "approval_requested",
                ticket_id,
                Jsonb(
                    {
                        "approval_id": row["approval_id"],
                        "action_type": action_type,
                        "amount": str(amount) if amount is not None else None,
                    }
                ),
            ),
        )

    return ApprovalRecord.model_validate(dict(row))


def decide_approval(
    approval_id: int,
    reviewer_id: str,
    decision: Literal["approved", "rejected"],
    reason: str,
) -> ApprovalRecord:
    """Record a human decision and its audit event atomically."""

    if approval_id <= 0 or not reviewer_id.strip():
        raise ValueError("A valid approval ID and reviewer ID are required.")

    if decision not in {"approved", "rejected"}:
        raise ValueError("Decision must be approved or rejected.")

    if not reason.strip():
        raise ValueError("A decision reason is required for the audit record.")

    with psycopg.connect(DATABASE_URL, connect_timeout=5, row_factory=dict_row) as conn:
        # Lock the request so concurrent reviewers cannot decide it twice.
        approval = conn.execute(
            """
            SELECT *
            FROM approvals
            WHERE approval_id = %s
            FOR UPDATE;
            """,
            (approval_id,),
        ).fetchone()

        if approval is None:
            raise LookupError("Approval request was not found.")

        if approval["approval_status"] != "pending":
            raise ValueError("This approval request has already been decided.")

        if approval["requested_by"] == reviewer_id:
            raise PermissionError("You cannot approve your own request.")

        reviewer = conn.execute(
            """
            SELECT user_id, user_role
            FROM users
            WHERE user_id = %s
              AND active = TRUE
              AND user_role IN ('support_agent', 'support_lead');
            """,
            (reviewer_id,),
        ).fetchone()

        if reviewer is None:
            raise PermissionError("Reviewer is not an active support user.")

        # High-value refunds must be reviewed by a support lead.
        if (
            approval["action_type"] == "refund"
            and approval["amount"] > REFUND_APPROVAL_LIMIT
            and reviewer["user_role"] != "support_lead"
        ):
            raise PermissionError(
                "Refunds above the approval limit require a support lead."
            )

        row = conn.execute(
            """
            UPDATE approvals
            SET approval_status = %s,
                decided_by = %s,
                decision_reason = %s,
                decided_at = NOW()
            WHERE approval_id = %s
              AND approval_status = 'pending'
            RETURNING *;
            """,
            (decision, reviewer_id, reason.strip(), approval_id),
        ).fetchone()

        if row is None:
            raise ValueError("Approval request could not be updated.")

        # Record the decision in the same transaction as the approval update.
        conn.execute(
            """
            INSERT INTO audit_events (
                actor_user_id, event_type, ticket_id, details
            )
            VALUES (%s, %s, %s, %s);
            """,
            (
                reviewer_id,
                f"approval_{decision}",
                approval["ticket_id"],
                Jsonb(
                    {
                        "approval_id": approval_id,
                        "action_type": approval["action_type"],
                        "amount": (
                            str(approval["amount"])
                            if approval["amount"] is not None
                            else None
                        ),
                        "requested_by": approval["requested_by"],
                        "decision_reason": reason.strip(),
                    }
                ),
            ),
        )

    return ApprovalRecord.model_validate(dict(row))
