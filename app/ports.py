"""Ports: the small interfaces the business code depends on.

SOLID: Dependency Inversion (services depend on these, not on Gemini or Groq)
and Interface Segregation (each interface is tiny).
"""

from typing import Protocol

from app.domain import Completion


class ChatModel(Protocol):
    name: str

    def complete(self, system: str, user: str) -> Completion: ...


class Embedder(Protocol):
    name: str
    min_similarity: float

    def embed(self, texts: list[str], kind: str) -> list[list[float]]:
        """kind is 'query' or 'document'."""
        ...
