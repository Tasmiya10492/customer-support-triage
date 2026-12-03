import pytest
from pydantic import ValidationError

from app.approval import ApprovalRecord


def test_valid_pending_reply_approval():
    """A pending reply approval must accept the expected structure."""
    approval = ApprovalRecord(
        approval_id=100,
        ticket_id="TEST001",
        action_type="send_reply",
        approval_status="pending",
        requested_by="AGENT001",
        decided_by=None,
        amount=None,
        decision_reason=None,
        action_payload={"draft_reply": "A test draft."},
    )

    assert approval.approval_status == "pending"
    assert approval.decided_by is None


def test_invalid_approval_status_is_rejected():
    """Only pending, approved, and rejected are valid states."""
    with pytest.raises(ValidationError):
        ApprovalRecord(
            approval_id=101,
            ticket_id="TEST002",
            action_type="send_reply",
            approval_status="executed",
            requested_by="AGENT001",
            decided_by=None,
            amount=None,
            decision_reason=None,
            action_payload={},
        )
