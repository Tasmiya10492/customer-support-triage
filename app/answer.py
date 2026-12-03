import os

import ollama
from dotenv import load_dotenv

from app.rag import search_knowledge_base

# Load local configuration explicitly.
load_dotenv(".env")

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen3.5:2b")

ABSTENTION_MESSAGE = (
    "I don't know based on the available support information. "
    "This question should be reviewed by a human support agent."
)


def generate_answer_with_citations(
    question: str,
    user_role: str,
    order_context: dict[str, str | None] | None = None,
    intent: str | None = None,
    refund_context: dict[str, str | bool | None] | None = None,
) -> tuple[str, list[dict[str, str]]]:
    """Generate a reply grounded in permitted KB evidence and verified data."""

    # Retrieve only knowledge-base sections permitted for this user's role.
    results = search_knowledge_base(question, user_role)

    if not results:
        return ABSTENTION_MESSAGE, []

    # Preserve citation metadata separately from the customer-facing reply.
    citation_records = [
        {
            "article_id": item["article_id"],
            "title": item["title"],
            "source_name": item.get("source_name", ""),
            "section_title": item["section_title"],
        }
        for item in results[:3]
    ]

    # Keep policy evidence separate from verified order and refund facts.
    context = "\n\n".join(
        (
            f"Source: [{item['article_id']}: {item['title']} "
            f"- {item['section_title']}]\n"
            f"Content: {item['content']}"
        )
        for item in results
    )

    citations = "\n".join(
        f"- [{item['article_id']}: {item['title']} - {item['section_title']}]"
        for item in results[:3]
    )

    # Refund eligibility comes from deterministic policy code, never the LLM.
    if intent == "refund" and order_context and refund_context:
        order_id = order_context.get("order_id", "the referenced order")
        amount = refund_context.get("amount", "unavailable")
        eligible = refund_context.get("eligible") is True
        reason = (
            refund_context.get("reason") or "The eligibility result is unavailable."
        )
        requires_lead = refund_context.get("requires_lead_approval") is True

        if not eligible:
            refund_message = (
                f"Our records show that order {order_id} is not eligible "
                f"for a refund under the current policy checks. {reason} "
                "No refund has been approved or processed."
            )
        elif requires_lead:
            refund_message = (
                f"Our initial policy checks indicate that order {order_id} "
                f"may qualify for a refund of ₹{amount}. Because the amount "
                "exceeds the approval threshold, a support lead must review "
                "the request before any refund can be approved. "
                "No refund has been approved or processed."
            )
        else:
            refund_message = (
                f"Our initial policy checks indicate that order {order_id} "
                f"may qualify for a refund of ₹{amount}. A support agent "
                "must review the request before any refund can be approved. "
                "No refund has been approved or processed."
            )

        return (
            (
                f"Thank you for contacting us about your refund. "
                f"{refund_message}\n\n"
                f"Relevant help articles:\n{citations}"
            ),
            citation_records,
        )

    # Use deterministic wording for other order-specific replies.
    # This prevents the LLM from inventing tracking events or delivery promises.
    if order_context:
        order_id = order_context.get("order_id", "the referenced order")
        order_status = order_context.get("order_status", "unavailable")
        tracking_number = order_context.get("tracking_number")

        tracking_text = (
            f" The recorded tracking reference is {tracking_number}."
            if tracking_number
            else " No tracking reference is available in our records."
        )

        return (
            (
                f"We're sorry for the frustration with your order. "
                f"Our records show that order {order_id} has status "
                f"'{order_status}'.{tracking_text} "
                "Our available system data does not confirm the package's "
                "current location or any carrier delivery events, so we "
                "cannot provide a verified location or delivery estimate. "
                "A support agent should review the tracking information "
                "before providing further updates.\n\n"
                f"Relevant help articles:\n{citations}"
            ),
            citation_records,
        )

    prompt = f"""
    You are a customer-support assistant. Write a short, accurate reply.

    STRICT FACTUAL RULES:

    1. Use ONLY the supplied knowledge-base evidence for policies and procedures.
    2. Use ONLY the verified order information for order-specific facts.
    3. Never invent carrier updates, delivery attempts, addresses, refunds,
       approvals, escalation commitments, or estimated delivery dates.
    4. Never claim that a refund was approved or processed unless the
       application explicitly confirms that action.
    5. Never claim that a report was escalated or a team was contacted
       unless the application confirms that action.
    6. Do not generate a separate source list yourself. The application
       will append verified knowledge-base citations to your reply.
    7. Be empathetic, concise, and directly answer the customer's question.
    8. If the available information cannot answer the question, say so
       and recommend human support review.

    KNOWLEDGE-BASE EVIDENCE:
    {context}

    CUSTOMER QUESTION:
    {question}

    Write a customer-facing reply. Remove any unsupported claim.
    """

    # Disable extended reasoning so the model focuses on the customer-facing reply.
    client = ollama.Client(host=OLLAMA_HOST)
    response = client.chat(
        model=LLM_MODEL,
        messages=[{"role": "user", "content": prompt}],
        think=False,
        options={"num_predict": 512},
    )

    answer = (response.message.content or "").strip()

    # Never return an empty model response as if it were a valid draft.
    if not answer:
        return ABSTENTION_MESSAGE, []

        # Append verified citations and return their structured metadata separately.
    return (
        (f"{answer}\n\nRelevant help articles:\n{citations}"),
        citation_records,
    )


def generate_answer(
    question: str,
    user_role: str,
    order_context: dict[str, str | None] | None = None,
    intent: str | None = None,
    refund_context: dict[str, str | bool | None] | None = None,
) -> str:
    """Keep the original string-returning interface for existing callers and tests."""

    answer, _ = generate_answer_with_citations(
        question=question,
        user_role=user_role,
        order_context=order_context,
        intent=intent,
        refund_context=refund_context,
    )
    return answer
