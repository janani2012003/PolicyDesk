"""Embeddings turn text into a list of numbers, so similar text sits close together."""

import hashlib
import math
from collections.abc import Callable
from typing import Any

import requests

from app.domain import ProviderError
from app.text import tokens

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:embedContent"


def normalise_vector(vector: list[float]) -> list[float]:
    length = math.sqrt(sum(v * v for v in vector))
    return [v / length for v in vector] if length else vector


def cosine(a: tuple[float, ...] | list[float], b: tuple[float, ...] | list[float]) -> float:
    """Both vectors are already length 1, so the dot product is the cosine."""
    if len(a) != len(b):
        return 0.0
    return sum(x * y for x, y in zip(a, b, strict=True))


class HashingEmbedder:
    """Free, offline and repeatable. It matches words and word parts, not meaning.

    Use it for tests and for demos without a key. Use a real model for quality.
    """

    name = "offline-hashing-256"
    min_similarity = 0.45

    def __init__(self, size: int = 256):
        self.size = size

    def _features(self, text: str) -> list[tuple[str, float]]:
        features = []
        for word in tokens(text):
            features.append((word, 1.0))
            padded = f"#{word}#"
            features += [(padded[i : i + 3], 0.3) for i in range(len(padded) - 2)]
        return features

    def embed(self, texts: list[str], kind: str) -> list[list[float]]:
        vectors = []
        for text in texts:
            vector = [0.0] * self.size
            for feature, weight in self._features(text):
                digest = hashlib.sha256(feature.encode()).digest()
                slot = int.from_bytes(digest[:4], "big") % self.size
                vector[slot] += weight if digest[4] % 2 else -weight
            vectors.append(normalise_vector(vector))
        return vectors


class GeminiEmbedder:
    """Real semantic embeddings. Tune min_similarity with your evaluation set."""

    min_similarity = 0.65

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-embedding-2",
        size: int = 768,
        post: Callable[..., Any] = requests.post,
    ):
        self.api_key, self.model, self.size, self.post = api_key, model, size, post
        self.name = f"{model}-{size}"

    def embed(self, texts: list[str], kind: str) -> list[list[float]]:
        prefix = "task: search result | query: " if kind == "query" else "title: none | text: "
        vectors = []
        for text in texts:
            try:
                response = self.post(
                    GEMINI_URL.format(model=self.model),
                    headers={"x-goog-api-key": self.api_key},
                    json={
                        "content": {"parts": [{"text": prefix + text}]},
                        "output_dimensionality": self.size,
                    },
                    timeout=20,
                )
                response.raise_for_status()
                values = response.json()["embedding"]["values"]
            except (requests.RequestException, KeyError, ValueError) as error:
                raise ProviderError("The embedding service did not answer.") from error
            vectors.append(normalise_vector([float(v) for v in values]))
        return vectors
