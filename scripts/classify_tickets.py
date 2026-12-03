import os

import psycopg
from dotenv import load_dotenv
from ollama import RequestError, ResponseError

from app.classifier import classify_ticket

# Load the local database configuration.
load_dotenv(".env")
DATABASE_URL = os.environ["DATABASE_URL"]


def classify_pending_tickets() -> None:
    """Classify unprocessed tickets and save their results in PostgreSQL."""

    # Fetch tickets that have not yet received a complete classification.
    select_sql = """
        SELECT ticket_id, message
        FROM tickets
        WHERE intent IS NULL
           OR urgency IS NULL
           OR sentiment IS NULL
           OR triage_reason IS NULL
        ORDER BY ticket_id;
    """

    update_sql = """
        UPDATE tickets
        SET intent = %s,
            urgency = %s,
            sentiment = %s,
            triage_reason = %s,
            updated_at = CURRENT_TIMESTAMP
        WHERE ticket_id = %s;
    """

    processed = 0
    failed = 0

    with psycopg.connect(DATABASE_URL) as conn:
        tickets = conn.execute(select_sql).fetchall()
        print(f"Tickets awaiting classification: {len(tickets)}")

        for ticket_id, message in tickets:
            try:
                # Generate and validate structured classification with Ollama.
                result = classify_ticket(message)

                # Save the validated classification against the original ticket.
                conn.execute(
                    update_sql,
                    (
                        result.intent,
                        result.urgency,
                        result.sentiment,
                        result.reason,
                        ticket_id,
                    ),
                )
                conn.commit()

                processed += 1
                print(
                    f"[{processed}/{len(tickets)}] {ticket_id}: "
                    f"{result.intent} | {result.urgency} | {result.sentiment}"
                )

            except (ValueError, psycopg.Error, RequestError, ResponseError) as exc:
                # Roll back only the failed ticket so other tickets can continue.
                conn.rollback()
                failed += 1
                print(f"FAILED {ticket_id}: {type(exc).__name__}: {exc}")

    print("\nClassification summary")
    print(f"Successfully classified: {processed}")
    print(f"Failed: {failed}")


if __name__ == "__main__":
    classify_pending_tickets()
