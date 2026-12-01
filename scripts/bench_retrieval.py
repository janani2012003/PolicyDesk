"""How does search time grow with the number of chunks? Measure, do not guess."""

import random
import time

from app.domain import Chunk
from app.embeddings import HashingEmbedder
from app.retrieval import search

WORDS = (
    "leave policy travel hotel claim laptop password server vendor invoice payment "
    "office visitor manager approval ticket access account security report"
).split()


def main() -> None:
    random.seed(1)
    embedder = HashingEmbedder()
    question = "vendor payment approval limit"
    query = embedder.embed([question], "query")[0]
    chunks: list[Chunk] = []
    print(f"{'chunks':>8}{'search ms':>12}")
    for size in (100, 1_000, 10_000):
        while len(chunks) < size:
            text = " ".join(random.choices(WORDS, k=60))
            vector = tuple(embedder.embed([text], "document")[0])
            chunks.append(Chunk(len(chunks), "d", "Doc", "general", "S", text, vector))
        started = time.perf_counter()
        for _ in range(3):
            search(question, query, chunks, embedder.min_similarity)
        print(f"{size:>8}{(time.perf_counter() - started) / 3 * 1000:>12.1f}")


if __name__ == "__main__":
    main()
