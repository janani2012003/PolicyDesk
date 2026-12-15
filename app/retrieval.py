
"""Hybrid keyword and vector retrieval."""

import math

from app.domain import Chunk, Hit
from app.embeddings import cosine
from app.text import tokens

K1, B = 1.5, 0.75
RRF_K = 60


def bm25_scores(query: list[str], documents: list[list[str]]) -> list[float]:
    """Score documents using BM25 keyword relevance."""
    total_docs = len(documents)

    if not total_docs:
        return []

    lengths = [len(doc) for doc in documents]
    average_length = sum(lengths) / total_docs

    if average_length == 0:
        return [0.0] * total_docs

    frequencies = {}

    for document in documents:
        for word in set(document):
            frequencies[word] = frequencies.get(word, 0) + 1

    scores = []

    for document, length in zip(documents, lengths):
        score = 0.0

        for word in set(query):
            tf = document.count(word)

            if not tf:
                continue

            df = frequencies.get(word, 0)
            idf = math.log(
                1 + (total_docs - df + 0.5) / (df + 0.5)
            )

            denominator = (
                tf + K1 * (1 - B + B * length / average_length)
            )

            score += idf * (tf * (K1 + 1)) / denominator

        scores.append(score)

    return scores


def reciprocal_rank_fusion(
    rankings: list[list[int]],
    k: int = RRF_K,
) -> dict[int, float]:
    """Combine ranked lists using reciprocal rank fusion."""
    fused = {}

    for ranking in rankings:
        for position, item in enumerate(ranking, start=1):
            fused[item] = fused.get(item, 0.0) + 1 / (k + position)

    return fused


def search(
    question: str,
    query_vector: list[float],
    chunks: list[Chunk],
    min_similarity: float,
    limit: int = 3,
) -> list[Hit]:
    """Retrieve relevant chunks using hybrid search and a relevance gate."""

    query = tokens(question)

    if not query or not chunks or limit <= 0:
        return []

    documents = [
        tokens(f"{chunk.doc_title} {chunk.section} {chunk.text}")
        for chunk in chunks
    ]

    keyword_scores = bm25_scores(query, documents)

    similarities = [
        cosine(query_vector, chunk.embedding)
        for chunk in chunks
    ]

    indexes = range(len(chunks))

    keyword_ranking = sorted(
        (i for i in indexes if keyword_scores[i] > 0),
        key=lambda i: (-keyword_scores[i], i),
    )

    vector_ranking = sorted(
        indexes,
        key=lambda i: (-similarities[i], i),
    )[:20]

    fused = reciprocal_rank_fusion([
        keyword_ranking,
        vector_ranking,
    ])

    # Temporary break-it experiment
    needed = min(2, len(set(query)))

    query_words = set(query)
    hits = []

    for index in sorted(fused, key=lambda i: (-fused[i], i)):
        overlap = len(query_words & set(documents[index]))
        similarity = similarities[index]

        if overlap >= needed or similarity >= min_similarity:
            hits.append(
                Hit(
                    chunk=chunks[index],
                    score=fused[index],
                    overlap=overlap,
                    similarity=similarity,
                )
            )

        if len(hits) >= limit:
            break

    return hits
