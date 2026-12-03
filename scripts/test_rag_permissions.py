import os

import psycopg
from dotenv import load_dotenv

from app.rag import search_knowledge_base

load_dotenv()

DATABASE_URL = os.environ["DATABASE_URL"]
TEST_CHUNK_ID = 7

# This question should retrieve the KB-004 missing-package section.
QUESTION = "What should I do if my package has not arrived?"


def main() -> None:
    # Save the original permissions so the test does not permanently alter the KB.
    with psycopg.connect(DATABASE_URL) as conn:
        original_roles = conn.execute(
            """
            SELECT allowed_roles
            FROM article_chunks
            WHERE chunk_id = %s;
            """,
            (TEST_CHUNK_ID,),
        ).fetchone()

        if original_roles is None:
            raise ValueError(f"Chunk {TEST_CHUNK_ID} was not found.")

        original_roles = original_roles[0]

    try:
        # Temporarily restrict this article section to support leads only.
        with psycopg.connect(DATABASE_URL) as conn:
            conn.execute(
                """
                UPDATE article_chunks
                SET allowed_roles = ARRAY['support_lead']
                WHERE chunk_id = %s;
                """,
                (TEST_CHUNK_ID,),
            )

        print("Temporary permission applied: support_lead only.")

        # Search as an agent: the restricted chunk must not be returned.
        agent_results = search_knowledge_base(
            question=QUESTION,
            user_role="support_agent",
        )

        agent_can_access = any(
            result["article_id"] == "KB-004"
            and result["section_title"] == "Customer Reports a Missing Package"
            for result in agent_results
        )

        print(f"\nSupport agent can access restricted chunk: {agent_can_access}")

        # Search as a lead: the same chunk should be returned if relevant.
        lead_results = search_knowledge_base(
            question=QUESTION,
            user_role="support_lead",
        )

        lead_can_access = any(
            result["article_id"] == "KB-004"
            and result["section_title"] == "Customer Reports a Missing Package"
            for result in lead_results
        )

        print(f"Support lead can access restricted chunk: {lead_can_access}")

        # Fail the test if either role receives the wrong access.
        assert not agent_can_access, (
            "Security failure: support agent accessed restricted content."
        )
        assert lead_can_access, (
            "Test failure: support lead could not access permitted content."
        )

        print("\nPASS: Role-based retrieval permissions work correctly.")

    finally:
        # Always restore the original permissions, even if an assertion or search fails.
        with psycopg.connect(DATABASE_URL) as conn:
            conn.execute(
                """
                UPDATE article_chunks
                SET allowed_roles = %s
                WHERE chunk_id = %s;
                """,
                (original_roles, TEST_CHUNK_ID),
            )

        print("Original article permissions restored.")


if __name__ == "__main__":
    main()
