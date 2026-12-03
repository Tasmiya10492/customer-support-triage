import os
import re
from pathlib import Path

import ollama
import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector

ROOT = Path(__file__).resolve().parents[1]
ARTICLES_DIR = ROOT / "data" / "articles"
EMBEDDING_MODEL = "nomic-embed-text:latest"
ALLOWED_ROLES = ["support_agent", "support_lead"]

load_dotenv(ROOT / ".env")
DATABASE_URL = os.environ["DATABASE_URL"]


def parse_article(path: Path) -> dict:
    """Read article metadata and extract searchable Markdown sections."""
    text = path.read_text(encoding="utf-8")

    title_match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    id_match = re.search(r"^- Article ID:\s*(.+)$", text, re.MULTILINE)
    source_match = re.search(r"^- Source:\s*(.+)$", text, re.MULTILINE)
    status_match = re.search(r"^- Status:\s*(.+)$", text, re.MULTILINE)

    if not all([title_match, id_match, source_match, status_match]):
        raise ValueError(f"Missing required metadata in {path.name}")

    # Split content by H2 headings so each support topic becomes one RAG chunk.
    sections = []
    current_heading = None
    current_lines = []

    for line in text.splitlines():
        if line.startswith("## "):
            if current_heading:
                content = "\n".join(current_lines).strip()
                if current_heading.casefold() != "poc scope" and content:
                    sections.append((current_heading, content))

            current_heading = line[3:].strip()
            current_lines = []
        elif current_heading:
            current_lines.append(line)

    if current_heading:
        content = "\n".join(current_lines).strip()
        if current_heading.casefold() != "poc scope" and content:
            sections.append((current_heading, content))

    if not sections:
        raise ValueError(f"No searchable sections found in {path.name}")

    return {
        "article_id": id_match.group(1).strip(),
        "title": title_match.group(1).strip(),
        "source_name": source_match.group(1).strip(),
        "article_status": status_match.group(1).strip().lower(),
        "sections": sections,
    }


def main():
    # Load every article in a predictable order and reject duplicate IDs.
    paths = sorted(ARTICLES_DIR.glob("KB-*.md"))
    if not paths:
        raise RuntimeError(f"No Markdown articles found in {ARTICLES_DIR}")

    articles = [parse_article(path) for path in paths]
    article_ids = [article["article_id"] for article in articles]

    if len(article_ids) != len(set(article_ids)):
        raise ValueError("Duplicate article IDs found.")

    chunks = [
        {
            "article_id": article["article_id"],
            "section_title": section_title,
            "content": content,
        }
        for article in articles
        for section_title, content in article["sections"]
    ]

    print(f"Articles found: {len(articles)}")
    print(f"Searchable sections: {len(chunks)}")
    print(f"Generating embeddings with {EMBEDDING_MODEL}...")

    # Generate all embeddings before modifying database records.
    response = ollama.embed(
        model=EMBEDDING_MODEL,
        input=[chunk["content"] for chunk in chunks],
    )
    embeddings = response.embeddings

    if len(embeddings) != len(chunks):
        raise RuntimeError("Embedding count does not match section count.")

    for embedding in embeddings:
        if len(embedding) != 768:
            raise ValueError(f"Expected 768 embedding dimensions, got {len(embedding)}")

    print(f"Generated {len(embeddings)} embeddings successfully.")

    # Register pgvector so psycopg can store Python embedding lists.
    with psycopg.connect(DATABASE_URL) as conn:
        register_vector(conn)

        with conn.cursor() as cur:
            for article in articles:
                cur.execute(
                    """
                    INSERT INTO help_articles (
                        article_id, title, source_name, article_status
                    )
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (article_id) DO UPDATE SET
                        title = EXCLUDED.title,
                        source_name = EXCLUDED.source_name,
                        article_status = EXCLUDED.article_status
                    """,
                    (
                        article["article_id"],
                        article["title"],
                        article["source_name"],
                        article["article_status"],
                    ),
                )

                # Replace old chunks for this article to keep reruns repeatable.
                cur.execute(
                    "DELETE FROM article_chunks WHERE article_id = %s",
                    (article["article_id"],),
                )

            for chunk, embedding in zip(chunks, embeddings):
                cur.execute(
                    """
                    INSERT INTO article_chunks (
                        article_id,
                        section_title,
                        content,
                        allowed_roles,
                        embedding
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        chunk["article_id"],
                        chunk["section_title"],
                        chunk["content"],
                        ALLOWED_ROLES,
                        embedding,
                    ),
                )

    print("Knowledge base seeded successfully.")
    print(f"Articles stored: {len(articles)}")
    print(f"Chunks stored: {len(chunks)}")


if __name__ == "__main__":
    main()
