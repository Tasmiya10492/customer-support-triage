import os
from typing import Literal

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from pydantic import BaseModel

from app.answer import generate_answer_with_citations
from app.approval import ApprovalRecord, request_approval
from app.classifier import TicketClassification, classify_ticket
from app.order_tools import OrderDetails, get_order
from app.refund_tools import RefundEligibility, check_refund_eligibility

# Load the local database configuration.
load_dotenv(".env")
DATABASE_URL = os.environ["DATABASE_URL"]


class TicketAgentResult(BaseModel):
    """Combined result returned by the ticket-processing agent."""

    ticket_id: str
    classification: TicketClassification
    order: OrderDetails | None
    refund: RefundEligibility | None
    draft_reply: str
    approvals: list[ApprovalRecord]
    status: Literal["approval_pending"]


def process_ticket(ticket_id: str, agent_id: str) -> TicketAgentResult:
    """Classify a ticket, inspect records, draft a reply and request approval."""

    # Fetch only tickets assigned to this active agent and their queue.
    select_sql = """
        SELECT
            t.ticket_id,
            t.customer_id,
            t.order_reference,
            t.customer_provided_order_reference,
            t.message,
            t.queue_name,
            t.ticket_status,
            t.draft_reply,
            u.user_role
        FROM tickets AS t
        JOIN users AS u
            ON u.user_id = t.assigned_agent_id
        WHERE t.ticket_id = %s
          AND t.assigned_agent_id = %s
          AND u.active = TRUE
          AND (
              u.assigned_queue = 'all'
              OR u.assigned_queue = t.queue_name
          );
    """

    with psycopg.connect(
        DATABASE_URL,
        connect_timeout=5,
        row_factory=dict_row,
    ) as conn:
        ticket = conn.execute(
            select_sql,
            (ticket_id, agent_id),
        ).fetchone()

    if ticket is None:
        raise PermissionError("Ticket not found or not assigned to this agent.")

    # Prevent processing a ticket that already has a saved draft.
    if ticket["draft_reply"] or ticket["ticket_status"] in {
        "draft_pending",
        "approval_pending",
    }:
        raise ValueError(
            "This ticket has already been processed. "
            "Please review its existing draft and approval status."
        )

    # Step 1: Classify the customer's message.
    classification = classify_ticket(ticket["message"])

    # Step 2: Retrieve only the order belonging to this customer.
    order = None
    refund = None

    if ticket["order_reference"]:
        order = get_order(
            ticket["order_reference"],
            ticket["customer_id"],
        )

        # Step 3: Apply deterministic refund policy checks.
        if order and classification.intent == "refund":
            refund = check_refund_eligibility(
                ticket["order_reference"],
                ticket["customer_id"],
            )

    # Step 4: Never use a customer-supplied order number as verified data.
    unverified_order_reference = (
        ticket["customer_provided_order_reference"] or ticket["order_reference"]
    )

    draft_citations = []

    if order is None and unverified_order_reference:
        # Do not repeat the unverified number or send it to the LLM.
        draft_reply = (
            "For your security, we need to verify that an order is "
            "associated with your account before accessing its details. "
            "A support agent must complete that verification before "
            "we can provide order-specific information."
        )
    else:
        # Pass only ownership-verified order facts to the answer generator.
        order_context = None

        if order:
            order_context = {
                "order_id": order.order_id,
                "order_status": order.order_status,
                "tracking_number": order.tracking_number,
            }

        # Pass the deterministic refund decision, never an LLM decision.
        refund_context = None

        if refund:
            refund_context = {
                "eligible": refund.eligible,
                "reason": refund.reason,
                "amount": str(refund.amount),
                "requires_lead_approval": refund.requires_lead_approval,
            }

        draft_reply, draft_citations = generate_answer_with_citations(
            question=ticket["message"],
            user_role=ticket["user_role"],
            order_context=order_context,
            intent=classification.intent,
            refund_context=refund_context,
        )

    if not draft_reply.strip():
        raise ValueError("The generated draft reply is empty.")

    # Save the classification and draft, but do not send the reply.
    update_sql = """
        UPDATE tickets
        SET intent = %s,
            urgency = %s,
            sentiment = %s,
            triage_reason = %s,
            draft_reply = %s,
            draft_citations = %s,
            ticket_status = 'draft_pending',
            updated_at = CURRENT_TIMESTAMP
        WHERE ticket_id = %s
          AND assigned_agent_id = %s;
    """

    with psycopg.connect(DATABASE_URL, connect_timeout=5) as conn:
        cursor = conn.execute(
            update_sql,
            (
                classification.intent,
                classification.urgency,
                classification.sentiment,
                classification.reason,
                draft_reply,
                Jsonb(draft_citations),
                ticket_id,
                agent_id,
            ),
        )

        if cursor.rowcount != 1:
            raise PermissionError("Ticket assignment changed; draft was not saved.")

    # Step 5: Ask a human to approve the proposed customer reply.
    approvals = [
        request_approval(
            ticket_id=ticket_id,
            action_type="send_reply",
            requested_by=agent_id,
            action_payload={
                "ticket_id": ticket_id,
                "draft_reply": draft_reply,
            },
        )
    ]

    # Step 6: Request refund approval only when policy checks pass.
    if refund is not None and refund.eligible:
        approvals.append(
            request_approval(
                ticket_id=ticket_id,
                action_type="refund",
                requested_by=agent_id,
                amount=refund.amount,
                action_payload={
                    "ticket_id": ticket_id,
                    "order_id": refund.order_id,
                    "amount": str(refund.amount),
                    "currency": "INR",
                },
            )
        )

    # Mark the ticket as awaiting a human decision.
    with psycopg.connect(DATABASE_URL, connect_timeout=5) as conn:
        conn.execute(
            """
            UPDATE tickets
            SET ticket_status = 'approval_pending',
                updated_at = CURRENT_TIMESTAMP
            WHERE ticket_id = %s
              AND assigned_agent_id = %s;
            """,
            (ticket_id, agent_id),
        )

    return TicketAgentResult(
        ticket_id=ticket_id,
        classification=classification,
        order=order,
        refund=refund,
        draft_reply=draft_reply,
        approvals=approvals,
        status="approval_pending",
    )
