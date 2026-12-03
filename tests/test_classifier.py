import pytest
from pydantic import ValidationError

from app.classifier import TicketClassification, classify_ticket


def test_valid_ticket_classification():
    """The classification schema accepts valid structured output."""
    result = TicketClassification(
        intent="refund",
        urgency="high",
        sentiment="negative",
        reason="The customer requests a refund for a returned order.",
    )

    assert result.intent == "refund"
    assert result.urgency == "high"
    assert result.sentiment == "negative"


def test_invalid_intent_is_rejected():
    """The schema must reject values outside the allowed intent list."""
    with pytest.raises(ValidationError):
        TicketClassification(
            intent="shopping",
            urgency="low",
            sentiment="neutral",
            reason="The customer asks for a product recommendation.",
        )


def test_invalid_urgency_is_rejected():
    """Urgency must be low, medium, or high."""
    with pytest.raises(ValidationError):
        TicketClassification(
            intent="delivery",
            urgency="critical",
            sentiment="negative",
            reason="The customer reports a delayed delivery.",
        )


def test_empty_ticket_message_is_rejected():
    """An empty message must fail before calling the LLM."""
    with pytest.raises(ValueError, match="must not be empty"):
        classify_ticket("   ")
