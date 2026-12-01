"""Chunking, embeddings and loading documents."""

import pytest

from app.chunking import chunk_document, split_words
from app.domain import Invalid, ProviderError
from app.embeddings import GeminiEmbedder, HashingEmbedder, cosine
from app.ingest import ingest_document, parse_front_matter

BODY = "## Parking\nParking is free for staff. Visitors pay at the gate."


def save(services, body=BODY, doc_id="parking-policy"):
    return ingest_document(
        services.db,
        services.embedder,
        "acme",
        "u-admin",
        doc_id,
        "Parking Policy",
        "general",
        body,
        services.clock(),
    )


@pytest.mark.req("FR-07")
def test_sections_become_chunks():
    chunks = chunk_document("# Title\n## One\nalpha\n## Two\nbeta")
    assert chunks == [("One", "alpha"), ("Two", "beta")]


@pytest.mark.req("FR-07")
def test_long_text_is_cut_with_overlap():
    pieces = split_words(" ".join(str(n) for n in range(250)), max_words=100, overlap=20)
    assert len(pieces) == 3
    assert pieces[0].split()[-20:] == pieces[1].split()[:20]
    with pytest.raises(ValueError):
        split_words("a b", max_words=5, overlap=5)


@pytest.mark.req("FR-07")
def test_saving_twice_changes_nothing(services):
    assert save(services) == "created"
    assert save(services) == "unchanged"
    assert save(services, BODY + " Bikes use gate two.") == "updated"
    with services.db.session() as conn:
        row = conn.execute("SELECT version FROM documents WHERE id = 'parking-policy'")
        assert row.fetchone()["version"] == 2


@pytest.mark.req("NFR-SEC-06")
def test_bad_input_is_refused(services):
    for doc_id, body in (("../etc", BODY), ("ok-id", "   ")):
        with pytest.raises(Invalid):
            save(services, body, doc_id)
    with pytest.raises(Invalid):
        parse_front_matter("no header")


@pytest.mark.req("FR-03")
def test_similar_text_has_a_closer_vector():
    a, b, c = HashingEmbedder().embed(
        ["annual leave days", "how many leave days a year", "vendor bank details"], "document"
    )
    assert cosine(a, b) > cosine(a, c)


class Reply:
    def raise_for_status(self):
        pass

    def json(self):
        return {"embedding": {"values": [3.0, 4.0]}}


@pytest.mark.req("NFR-MNT-01")
def test_gemini_embedding_request_shape():
    sent = {}

    def post(url, **kwargs):
        sent.update(url=url, **kwargs)
        return Reply()

    vector = GeminiEmbedder("key", size=2, post=post).embed(["hi"], "query")[0]
    assert vector == [0.6, 0.8]
    assert sent["url"].endswith("gemini-embedding-2:embedContent")
    assert sent["json"]["content"]["parts"][0]["text"] == "task: search result | query: hi"
    with pytest.raises(ProviderError):
        GeminiEmbedder("key", post=lambda *a, **k: (_ for _ in ()).throw(ValueError())).embed(
            ["x"], "query"
        )
