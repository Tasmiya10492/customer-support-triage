import os

import ollama
import psycopg
from dotenv import load_dotenv
from pgvector import Vector
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row

load_dotenv()

# Read database and local Ollama settings from the environment.
DATABASE_URL = os.environ["DATABASE_URL"]
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "nomic-embed-text:latest")
DEFAULT_TOP_K = int(os.getenv("TOP_K", "5"))
DEFAULT_SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.40"))

# Only these authenticated application roles can search help articles.
ALLOWED_ROLES = {"support_agent", "support_lead"}
EMBEDDING_DIMENSIONS = 768


def search_knowledge_base(
    question: str,
    user_role: str,
    top_k: int | None = None,
    similarity_threshold: float | None = None,
) -> list[dict]:
    """Return relevant help-article chunks visible to the supplied role."""

    # Reject empty questions and roles that are not recognized by the application.
    if not question.strip():
        raise ValueError("Question must not be empty.")

    if user_role not in ALLOWED_ROLES:
        raise ValueError("User role is not permitted to search the knowledge base.")

    # Use configured defaults unless the caller provides custom search settings.
    result_limit = DEFAULT_TOP_K if top_k is None else top_k
    threshold = (
        DEFAULT_SIMILARITY_THRESHOLD
        if similarity_threshold is None
        else similarity_threshold
    )

    if result_limit < 1:
        raise ValueError("top_k must be at least 1.")

    if not 0 <= threshold <= 1:
        raise ValueError("similarity_threshold must be between 0 and 1.")

    # Convert the question into a vector using the locally running Ollama model.
    client = ollama.Client(host=OLLAMA_HOST)
    response = client.embed(model=EMBEDDING_MODEL, input=question)
    embedding = response.embeddings[0]

    # Ensure the question vector matches the database's 768-dimensional vector column.
    if len(embedding) != EMBEDDING_DIMENSIONS:
        raise ValueError(
            f"Expected {EMBEDDING_DIMENSIONS} embedding dimensions, "
            f"received {len(embedding)}."
        )

    sql = """
        WITH ranked AS (
            SELECT
                a.article_id,
                a.title,
                a.source_name,
                c.section_title,
                c.content,
                1 - (c.embedding <=> %(embedding)s) AS similarity,
                c.embedding <=> %(embedding)s AS distance
            FROM article_chunks AS c
            JOIN help_articles AS a
                ON a.article_id = c.article_id
            WHERE a.article_status = 'active'
                AND c.embedding IS NOT NULL
                AND %(user_role)s = ANY(c.allowed_roles)
        )
        SELECT
            article_id,
            title,
            source_name,
            section_title,
            content,
            similarity
        FROM ranked
        WHERE similarity >= %(threshold)s
        ORDER BY distance ASC
        LIMIT %(top_k)s;
    """

    # Pass the vector and search settings safely as SQL parameters.
    params = {
        "embedding": Vector(embedding),
        "user_role": user_role,
        "threshold": threshold,
        "top_k": result_limit,
    }

    # Retrieve only active article chunks that the supplied role is allowed to see.
    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        register_vector(conn)
        rows = conn.execute(sql, params).fetchall()

    # Return article details and section information for later answer citations.
    return [dict(row) for row in rows]
