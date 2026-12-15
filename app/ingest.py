
"""Validate, embed and save policy documents."""

import hashlib
import json
import re

from app import repo
from app.domain import Invalid
from app.db import Database
from app.embeddings import HashingEmbedder
from app.chunking import chunk_document

SAFE_ID = re.compile(r"^[a-z0-9][a-z0-9-]{1,60}$")


def parse_front_matter(raw: str) -> tuple[dict[str, str], str]:
    """Read simple YAML-style front matter from a Markdown document."""
    if not raw.startswith("---"):
        raise Invalid("Document front matter is missing.")

    lines = raw.splitlines()

    if len(lines) < 3:
        raise Invalid("Document front matter is invalid.")

    try:
        end = lines.index("---", 1)
    except ValueError as error:
        raise Invalid("Document front matter is invalid.") from error

    metadata = {}

    for line in lines[1:end]:
        if ":" not in line:
            raise Invalid("Document front matter is invalid.")

        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()

        if not key or not value:
            raise Invalid("Document front matter is invalid.")

        metadata[key] = value.strip("'\"")

    body = "\n".join(lines[end + 1:]).strip()

    if not metadata or not body:
        raise Invalid("Document front matter or body is empty.")

    return metadata, body


def ingest_document(
    db: Database,
    embedder,
    tenant_id: str,
    actor_id: str,
    doc_id: str,
    title: str,
    department: str,
    body: str,
    now: float,
) -> str:
    """Save a new document, update a changed one, or skip unchanged content."""

    if (
        not SAFE_ID.fullmatch(doc_id)
        or not title.strip()
        or not SAFE_ID.fullmatch(department)
    ):
        raise Invalid("Check the document id, title and department.")

    pieces = chunk_document(body)

    if not pieces:
        raise Invalid("The document has no text.")

    digest = hashlib.sha256(
        json.dumps(
            [title, department, body, embedder.name],
            ensure_ascii=False,
        ).encode("utf-8")
    ).hexdigest()

    with db.session() as conn:
        old = conn.execute(
            """
            SELECT content_hash, version
            FROM documents
            WHERE tenant_id = ? AND id = ?
            """,
            (tenant_id, doc_id),
        ).fetchone()

    if old and old["content_hash"] == digest:
        return "unchanged"

    texts = [
        f"{title}. {section}. {text}"
        for section, text in pieces
    ]

    # Embedding happens outside the database transaction.
    vectors = embedder.embed(texts, "document")

    if len(vectors) != len(pieces):
        raise Invalid("Embedding count does not match document chunks.")

    with db.session(write=True) as conn:
        conn.execute(
            """
            DELETE FROM documents
            WHERE tenant_id = ? AND id = ?
            """,
            (tenant_id, doc_id),
        )

        version = old["version"] + 1 if old else 1

        conn.execute(
            """
            INSERT INTO documents
            (tenant_id, id, title, department, version, content_hash, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                tenant_id,
                doc_id,
                title,
                department,
                version,
                digest,
                now,
            ),
        )

        conn.executemany(
            """
            INSERT INTO chunks
            (tenant_id, doc_id, section, text, embedding, embed_model)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    tenant_id,
                    doc_id,
                    section,
                    text,
                    json.dumps(vector),
                    embedder.name,
                )
                for (section, text), vector in zip(
                    pieces, vectors, strict=True
                )
            ],
        )

        repo.add_audit(
            conn,
            tenant_id,
            actor_id,
            "document_saved",
            doc_id,
            now,
        )

    return "updated" if old else "created"
