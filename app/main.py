"""FastAPI application for the customer support ticket triage agent."""

import os
import secrets
from pathlib import Path
from typing import Annotated, Literal

import httpx
import psycopg
import structlog
from dotenv import load_dotenv
from fastapi import (
    Depends,
    FastAPI,
    Header,
    HTTPException,
    Query,
    Request,
    Response,
    status,
)
from fastapi.staticfiles import StaticFiles
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from app.agent import process_ticket
from app.approval import REFUND_APPROVAL_LIMIT, decide_approval
from app.auth import (
    authenticate_password,
    create_session,
    get_current_user,
    revoke_session,
)

load_dotenv(".env")

DATABASE_URL = os.environ["DATABASE_URL"]

# n8n receives ticket-routing events; an empty URL disables the integration.
N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "").strip()

# Shared secret authenticates escalation callbacks originating from n8n.
N8N_CALLBACK_SECRET = os.getenv("N8N_CALLBACK_SECRET", "").strip()

# Emit structured logs so API activity can be inspected consistently.
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.add_log_level,
        structlog.processors.JSONRenderer(),
    ],
    logger_factory=structlog.PrintLoggerFactory(),
)

logger = structlog.get_logger()

app = FastAPI(
    title="Customer Support Ticket Triage Agent",
    version="0.1.0",
    description="Authenticated ticket triage, draft generation, and approval API.",
)


class LoginRequest(BaseModel):
    """Username and password submitted by a dashboard user."""

    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=200)


@app.post("/auth/login")
def login_user_endpoint(request: LoginRequest, response: Response) -> dict:
    """Authenticate a dashboard user and issue an HTTP-only session cookie."""
    try:
        user = authenticate_password(request.username, request.password)
        if user is None:
            raise HTTPException(status_code=401, detail="Invalid username or password.")

        token = create_session(user["user_id"])
        response.set_cookie(
            key="session_token",
            value=token,
            httponly=True,
            secure=False,
            samesite="lax",
            max_age=8 * 60 * 60,
            path="/",
        )
        return {"user": user}
    except psycopg.Error as exc:
        raise HTTPException(
            status_code=503, detail="Login service unavailable."
        ) from exc


@app.get("/auth/me")
def current_dashboard_user(
    current_user: Annotated[dict, Depends(get_current_user)],
) -> dict:
    """Return the identity associated with the active session."""
    return current_user


@app.post("/auth/logout")
def logout_user_endpoint(request: Request, response: Response) -> dict:
    """Revoke the current session and clear its browser cookie."""
    try:
        revoke_session(request.cookies.get("session_token"))
    except psycopg.Error as exc:
        raise HTTPException(
            status_code=503, detail="Logout service unavailable."
        ) from exc

    response.delete_cookie("session_token", path="/", httponly=True, samesite="lax")
    return {"logged_out": True}


CurrentUser = Annotated[dict, Depends(get_current_user)]


class ApprovalDecisionRequest(BaseModel):
    """Input required from a human reviewer."""

    decision: Literal["approved", "rejected"]
    reason: str = Field(min_length=5, max_length=500)


class EscalationAuditRequest(BaseModel):
    """Minimal metadata received from n8n for an escalation event."""

    ticket_id: str = Field(min_length=1, max_length=50)
    intent: str = Field(min_length=1, max_length=50)
    urgency: Literal["high"]
    sentiment: Literal["negative", "neutral", "positive"]
    refund_amount: float | None = Field(default=None, ge=0)
    route: Literal["support_lead"]


@app.post("/internal/n8n/escalation")
def record_n8n_escalation(
    request: EscalationAuditRequest,
    callback_secret: Annotated[
        str | None,
        Header(alias="X-N8N-Callback-Secret"),
    ] = None,
) -> dict:
    """Authenticate n8n and persist an escalation event."""

    if not N8N_CALLBACK_SECRET:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="n8n callback authentication is not configured.",
        )

    if callback_secret is None or not secrets.compare_digest(
        callback_secret,
        N8N_CALLBACK_SECRET,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid callback credentials.",
        )

    details = {
        "intent": request.intent,
        "urgency": request.urgency,
        "sentiment": request.sentiment,
        "refund_amount": (
            str(request.refund_amount) if request.refund_amount is not None else None
        ),
        "route": request.route,
        "source": "n8n",
    }

    try:
        with psycopg.connect(DATABASE_URL, connect_timeout=5) as conn:
            row = conn.execute(
                """
                INSERT INTO audit_events (
                    actor_user_id,
                    event_type,
                    ticket_id,
                    details
                )
                SELECT NULL, 'ticket_escalated', %s, %s
                WHERE EXISTS (
                    SELECT 1 FROM tickets WHERE ticket_id = %s
                )
                RETURNING audit_id;
                """,
                (
                    request.ticket_id,
                    Jsonb(details),
                    request.ticket_id,
                ),
            ).fetchone()

            if row is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Ticket not found.",
                )

        logger.info(
            "ticket_escalation_recorded",
            ticket_id=request.ticket_id,
            audit_id=row[0],
        )

        return {
            "recorded": True,
            "audit_id": row[0],
            "ticket_id": request.ticket_id,
            "event_type": "ticket_escalated",
        }

    except psycopg.Error as exc:
        logger.error(
            "ticket_escalation_audit_failed",
            ticket_id=request.ticket_id,
            error_type=type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not record escalation event.",
        ) from exc


@app.get("/health")
def health_check() -> dict:
    """Report API health and verify that PostgreSQL is reachable."""

    try:
        with psycopg.connect(DATABASE_URL, connect_timeout=5) as conn:
            conn.execute("SELECT 1")

        return {"status": "healthy", "database": "connected"}

    except psycopg.Error as exc:
        logger.error("health_check_failed", error_type=type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is unavailable.",
        ) from exc


@app.get("/tickets")
def list_tickets(
    current_user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[dict]:
    """List only tickets the authenticated user is allowed to view."""

    try:
        with psycopg.connect(
            DATABASE_URL,
            connect_timeout=5,
            row_factory=dict_row,
        ) as conn:
            tickets = conn.execute(
                """
                SELECT
                    t.ticket_id,
                    t.subject,
                    t.message,
                    t.queue_name,
                    t.ticket_status,
                    t.urgency,
                    t.sentiment,
                    t.intent,
                    t.triage_reason,
                    t.draft_reply,
                    t.draft_citations,
                    t.assigned_agent_id,
                    t.created_at,
                    t.updated_at,

                    -- Return only an order verified against its customer.
                    o.order_id AS verified_order_id,
                    o.order_status AS verified_order_status,
                    o.tracking_number AS verified_tracking_number

                FROM tickets AS t

                LEFT JOIN orders AS o
                    ON o.order_id = t.order_reference
                    AND o.customer_id = t.customer_id

                WHERE (
                    %s = 'support_lead'
                    OR t.assigned_agent_id = %s
                )
                ORDER BY t.created_at DESC
                LIMIT %s;
                """,
                (
                    current_user["user_role"],
                    current_user["user_id"],
                    limit,
                ),
            ).fetchall()

        return [dict(ticket) for ticket in tickets]

    except psycopg.Error as exc:
        logger.error("ticket_list_failed", error_type=type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Ticket service is temporarily unavailable.",
        ) from exc


@app.post("/tickets/{ticket_id}/process")
def process_ticket_endpoint(
    ticket_id: str,
    current_user: CurrentUser,
) -> dict:
    """Run triage as the authenticated, assigned support agent."""

    try:
        result = process_ticket(
            ticket_id=ticket_id,
            agent_id=current_user["user_id"],
        )

        logger.info(
            "ticket_processed",
            ticket_id=ticket_id,
            actor_user_id=current_user["user_id"],
        )

        # Convert the Pydantic result into JSON-compatible data.
        result_payload = result.model_dump(mode="json")

        workflow_status = {"delivery": "disabled"}

        if N8N_WEBHOOK_URL:
            # Send only the fields needed for escalation routing.
            # Send only routing metadata; keep drafts and customer details in FastAPI.
            workflow_payload = {
                "ticket_id": result_payload["ticket_id"],
                "classification": {
                    "intent": result_payload["classification"]["intent"],
                    "urgency": result_payload["classification"]["urgency"],
                    "sentiment": result_payload["classification"]["sentiment"],
                },
                "refund": (
                    {
                        "amount": result_payload["refund"]["amount"],
                        "eligible": result_payload["refund"]["eligible"],
                        "requires_lead_approval": (
                            result_payload["refund"]["requires_lead_approval"]
                        ),
                    }
                    if result_payload["refund"]
                    else None
                ),
                "approvals": [
                    {
                        "approval_id": item["approval_id"],
                        "action_type": item["action_type"],
                        "approval_status": item["approval_status"],
                        "amount": item["amount"],
                    }
                    for item in result_payload["approvals"]
                ],
                "status": result_payload["status"],
            }

            try:
                response = httpx.post(
                    N8N_WEBHOOK_URL,
                    json=workflow_payload,
                    timeout=5.0,
                )
                response.raise_for_status()

                workflow_status = {
                    "delivery": "sent",
                    "result": response.json(),
                }

                logger.info(
                    "n8n_workflow_triggered",
                    ticket_id=ticket_id,
                )

            except (httpx.HTTPError, ValueError) as exc:
                # Keep ticket processing successful even if n8n is unavailable.
                workflow_status = {"delivery": "failed"}

                logger.warning(
                    "n8n_workflow_failed",
                    ticket_id=ticket_id,
                    error_type=type(exc).__name__,
                )

        result_payload["workflow"] = workflow_status
        return result_payload

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to process this ticket.",
        ) from exc

    except psycopg.Error as exc:
        logger.error(
            "ticket_processing_database_error",
            ticket_id=ticket_id,
            error_type=type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Ticket processing is temporarily unavailable.",
        ) from exc

    except Exception as exc:
        logger.error(
            "ticket_processing_failed",
            ticket_id=ticket_id,
            error_type=type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ticket processing failed.",
        ) from exc


@app.get("/approvals")
def list_approvals(current_user: CurrentUser) -> list[dict]:
    """Show approvals for assigned tickets, or all approvals to a lead."""

    try:
        with psycopg.connect(
            DATABASE_URL,
            connect_timeout=5,
            row_factory=dict_row,
        ) as conn:
            approvals = conn.execute(
                """
                SELECT
                    a.approval_id,
                    a.ticket_id,
                    t.subject,
                    a.action_type,
                    a.approval_status,

                    COALESCE(requested_user.full_name, a.requested_by)
                        AS requested_by,

                    CASE
                        WHEN a.decided_by IS NULL THEN NULL
                        ELSE COALESCE(decided_user.full_name, a.decided_by)
                    END AS decided_by,

                    a.amount,
                    a.decision_reason,
                    a.action_payload,
                    a.requested_at,
                    a.decided_at,

                    -- Check whether the current user can decide this request.
                    CASE
                        WHEN a.approval_status <> 'pending' THEN FALSE
                        WHEN a.requested_by = %s THEN FALSE
                        WHEN (
                            a.action_type = 'refund'
                            AND a.amount > %s
                            AND %s <> 'support_lead'
                        ) THEN FALSE
                        ELSE TRUE
                    END AS can_decide,

                    -- Explain why decision buttons are unavailable.
                    CASE
                        WHEN a.approval_status <> 'pending'
                            THEN 'This request has already been decided.'
                        WHEN a.requested_by = %s
                            THEN 'You cannot approve or reject your own request.'
                        WHEN (
                            a.action_type = 'refund'
                            AND a.amount > %s
                            AND %s <> 'support_lead'
                        )
                            THEN 'A support lead must approve refunds above the approval limit.'
                        ELSE NULL
                    END AS decision_message

                FROM approvals AS a

                JOIN tickets AS t
                  ON t.ticket_id = a.ticket_id

                LEFT JOIN users AS requested_user
                  ON requested_user.user_id = a.requested_by

                LEFT JOIN users AS decided_user
                  ON decided_user.user_id = a.decided_by

                WHERE (
                    %s = 'support_lead'
                    OR t.assigned_agent_id = %s
                )

                ORDER BY a.requested_at DESC;
                """,
                (
                    current_user["user_id"],
                    REFUND_APPROVAL_LIMIT,
                    current_user["user_role"],
                    current_user["user_id"],
                    REFUND_APPROVAL_LIMIT,
                    current_user["user_role"],
                    current_user["user_role"],
                    current_user["user_id"],
                ),
            ).fetchall()

        return [dict(approval) for approval in approvals]

    except psycopg.Error as exc:
        logger.error("approval_list_failed", error_type=type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Approval service is temporarily unavailable.",
        ) from exc


@app.post("/approvals/{approval_id}/decide")
def decide_approval_endpoint(
    approval_id: int,
    request: ApprovalDecisionRequest,
    current_user: CurrentUser,
) -> dict:
    """Record a human approval decision using the authenticated identity."""

    try:
        result = decide_approval(
            approval_id=approval_id,
            reviewer_id=current_user["user_id"],
            decision=request.decision,
            reason=request.reason,
        )

        logger.info(
            "approval_decided",
            approval_id=approval_id,
            actor_user_id=current_user["user_id"],
            decision=request.decision,
        )

        return result.model_dump(mode="json")

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to decide this approval.",
        ) from exc

    except psycopg.Error as exc:
        logger.error(
            "approval_decision_database_error",
            approval_id=approval_id,
            error_type=type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Approval service is temporarily unavailable.",
        ) from exc


# Serve the dashboard separately from the authenticated API endpoints.
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app.mount(
    "/dashboard",
    StaticFiles(directory=FRONTEND_DIR, html=True),
    name="dashboard",
)
