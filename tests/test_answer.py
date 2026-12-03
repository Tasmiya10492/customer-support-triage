from types import SimpleNamespace

import app.answer as answer_module

# Reusable fake KB result so tests do not need a real database.
SAMPLE_RESULTS = [
    {
        "article_id": "KB-002",
        "title": "Shipping and Delivery",
        "section_title": "Delayed Shipments",
        "content": "Customers can check their order tracking reference.",
    },
    {
        "article_id": "KB-003",
        "title": "Order Tracking",
        "section_title": "Tracking Your Order",
        "content": "Use the tracking reference to check shipment progress.",
    },
]


class FakeOllamaClient:
    """Simulate an Ollama response without calling a real LLM."""

    def __init__(self, response_text):
        self.response_text = response_text

    def chat(self, **kwargs):
        return SimpleNamespace(message=SimpleNamespace(content=self.response_text))


def test_general_answer_includes_verified_citations(monkeypatch):
    """A general LLM answer must include citations from retrieved KB records."""
    monkeypatch.setattr(
        answer_module,
        "search_knowledge_base",
        lambda question, role: SAMPLE_RESULTS,
    )
    monkeypatch.setattr(
        answer_module.ollama,
        "Client",
        lambda host: FakeOllamaClient("You can track your order using its reference."),
    )

    result = answer_module.generate_answer(
        "How can I track my order?",
        "support_agent",
    )

    assert "You can track your order using its reference." in result
    assert "KB-002" in result
    assert "Shipping and Delivery" in result
    assert "Delayed Shipments" in result
    assert "KB-003" in result


def test_empty_llm_response_returns_abstention(monkeypatch):
    """An empty LLM response must not become a customer-facing draft."""
    monkeypatch.setattr(
        answer_module,
        "search_knowledge_base",
        lambda question, role: SAMPLE_RESULTS,
    )
    monkeypatch.setattr(
        answer_module.ollama,
        "Client",
        lambda host: FakeOllamaClient(""),
    )

    result = answer_module.generate_answer(
        "How can I track my order?",
        "support_agent",
    )

    assert result == answer_module.ABSTENTION_MESSAGE


def test_no_retrieved_articles_returns_abstention(monkeypatch):
    """Without permitted KB evidence, the application must abstain."""
    monkeypatch.setattr(
        answer_module,
        "search_knowledge_base",
        lambda question, role: [],
    )

    # If Ollama is called, this test should fail immediately.
    def unexpected_ollama_call(host):
        raise AssertionError("Ollama should not be called without KB evidence")

    monkeypatch.setattr(
        answer_module.ollama,
        "Client",
        unexpected_ollama_call,
    )

    result = answer_module.generate_answer(
        "Can you recommend a smartphone?",
        "support_agent",
    )

    assert result == answer_module.ABSTENTION_MESSAGE


def test_order_answer_includes_order_facts_and_citations(monkeypatch):
    """A verified order response must retain its facts and source citations."""
    monkeypatch.setattr(
        answer_module,
        "search_knowledge_base",
        lambda question, role: SAMPLE_RESULTS,
    )

    result = answer_module.generate_answer(
        "Where is my order?",
        "support_agent",
        order_context={
            "order_id": "10234",
            "order_status": "shipped",
            "tracking_number": "TRK000001",
        },
    )

    assert "10234" in result
    assert "shipped" in result
    assert "TRK000001" in result
    assert "KB-002" in result
    assert "Delayed Shipments" in result
