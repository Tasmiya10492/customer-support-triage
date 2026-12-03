import json
import os
import re
from typing import Literal

import ollama
from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError

# Load local Ollama configuration.
load_dotenv(".env")

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen3.5:2b")


# Define the exact classification fields and permitted values.
class TicketClassification(BaseModel):
    intent: Literal[
        "delivery",
        "refund",
        "return",
        "cancellation",
        "payment",
        "damaged_item",
        "complaint",
        "other",
    ]
    urgency: Literal["low", "medium", "high"]
    sentiment: Literal["positive", "neutral", "negative"]
    reason: str = Field(min_length=5, max_length=250)


def classify_ticket(message: str) -> TicketClassification:
    """Classify a support ticket and validate the model's structured output."""

    if not message.strip():
        raise ValueError("Ticket message must not be empty.")

    client = ollama.Client(host=OLLAMA_HOST)

    prompt = f"""
    You are a customer support ticket classification system.
    Classify only what the customer actually communicates.
    Do not assume facts, emotions, or urgency that are not expressed.

    INTENT — choose exactly one:

    - delivery: all order delivery and shipment questions, including
      tracking numbers, tracking page status, in-transit updates,
      delayed, missing, or undelivered orders.
    - refund: refund eligibility, refund requests, refund status,
      refund processing, or refund payment questions.
    - return: returning an item, return pickup, or initiating
      a return when no refund is requested.
    - cancellation: cancelling an order.
    - payment: failed payments, duplicate charges, or money
      deducted incorrectly during a payment transaction.
    - damaged_item: damaged, broken, or defective products.
    - complaint: explicit general dissatisfaction or a request
      to escalate poor support, when no more specific intent fits.
    - other: invoices, receipts, general information, product
      recommendations, or requests outside the other categories.

    INTENT DISAMBIGUATION:
    1. Asking about money back after a return means refund.
    2. Asking about refund eligibility or processing means refund.
    3. A return request without a refund request means return.
    4. An invoice download request alone means other, not payment.
    5. A payment failure or an incorrect bank deduction means payment.
    6. A damaged product means damaged_item, even if the customer
       expresses frustration.
    7. Use complaint only when no specific intent describes the issue.
    8. Prefer the customer's requested outcome over incidental details.


    URGENCY — choose exactly one:

    - high: serious financial problems, broken products requiring
      replacement or refund, packages marked delivered but not
      received, explicit manager escalation, or severe unresolved
      customer problems.

    - medium: damaged products without an urgent replacement or
      refund request, refund status enquiries, and cancellations
      explicitly requested before shipment.

    - low: routine cancellations, general information requests,
      routine tracking, ordinary returns, and non-urgent enquiries.

    URGENCY PRIORITY RULES:
    1. If the customer explicitly asks to cancel before shipment,
       classify as medium urgency.
    2. If the customer simply wants to cancel or has changed
       their mind without mentioning shipment timing, classify
       as low urgency.
    3. Never assume an order is awaiting shipment unless the
       customer or verified order information establishes it.
    4. A broken product with an explicit replacement or refund
       request is high urgency.
    5. A failed payment with money deducted is high urgency.
    6. A damaged or cracked item without an explicit urgent
       replacement or refund request is medium urgency.
    7. Asking when an expected refund will be credited is medium.
    8. "Marked delivered but never received" is high urgency.
    9. Explicit manager escalation is high urgency.
    10. Do not classify a ticket as high merely because it contains
        an exclamation mark or sounds annoyed.
    11. Do not invent deadlines, financial loss, or delivery delays.


    SENTIMENT — choose exactly one:

    - positive: gratitude, satisfaction, or clearly positive feedback.
    - negative: explicit anger, frustration, disappointment,
    dissatisfaction, or a customer reporting a defective,
    broken, or cracked product.
    - neutral: factual questions, routine requests, and polite
    requests without expressed dissatisfaction.


    SENTIMENT RULES:
    1. Wanting to return an item because it does not fit is neutral
    unless dissatisfaction is expressed.
    2. Reporting a broken or cracked product is negative sentiment,
    even without angry wording.
    3. A package marked delivered when the customer says they
    never received it implies dissatisfaction and is negative.
    4. A damaged item is not automatically high urgency.
    5. Routine cancellation or information requests are neutral
    unless the customer expresses dissatisfaction.
    6. Classify expressed or clearly implied dissatisfaction,
    not just the topic.


    Provide a short reason based only on the customer's message.
    Do not invent facts.

    Customer message:
    {message}
    """

    # Retry once if the model returns invalid structured output.
    for attempt in range(2):
        try:
            response = client.chat(
                model=LLM_MODEL,
                messages=[
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
                format=TicketClassification.model_json_schema(),
                think=False,
                options={
                    "num_predict": 256,
                    "temperature": 0,
                    "seed": 42,
                },
            )

            result = json.loads(response.message.content)
            classification = TicketClassification.model_validate(result)

            # Enforce the explicit pre-shipment cancellation policy.
            # The rule applies only when the LLM identifies cancellation.
            pre_shipment_cancellation = re.search(
                r"\b(before (?:it is |the order is )?shipped|"
                r"before shipment|before dispatch|before it ships|"
                r"not yet shipped)\b",
                message,
                re.IGNORECASE,
            )

            if (
                classification.intent == "cancellation"
                and classification.urgency == "low"
                and pre_shipment_cancellation
            ):
                classification = classification.model_copy(
                    update={
                        "urgency": "medium",
                        "reason": (
                            "Cancellation requested before shipment; "
                            "timely handling is required."
                        ),
                    }
                )

            return classification

        except (json.JSONDecodeError, ValidationError) as exc:
            if attempt == 1:
                raise ValueError(
                    "Ticket classification failed after one retry."
                ) from exc

            prompt += (
                "\nYour previous output was invalid. "
                "Return valid JSON matching the requested schema exactly."
            )

    raise ValueError("Ticket classification could not be completed.")
