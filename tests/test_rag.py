import pytest

from app.rag import search_knowledge_base


def test_delivery_question_retrieves_relevant_articles():
    """A supported delivery question should retrieve relevant evidence."""
    results = search_knowledge_base(
        "My order has not arrived. How can I check the delivery status?",
        "support_agent",
    )

    assert results
    assert any(item["article_id"] in {"KB-002", "KB-003", "KB-004"} for item in results)


def test_unsupported_question_returns_no_chunks():
    """An unrelated question must not receive irrelevant policy evidence."""
    results = search_knowledge_base(
        "Can you recommend which smartphone I should buy for photography?",
        "support_agent",
    )

    assert results == []


def test_unknown_role_cannot_search_knowledge_base():
    """Only authorized application roles can retrieve help articles."""
    with pytest.raises(ValueError, match="not permitted"):
        search_knowledge_base(
            "How do I track my order?",
            "customer",
        )
