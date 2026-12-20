
"""Adapters for AI models. All of them look the same to the rest of the app.

SOLID: Open/Closed (add a provider by adding a class) and Liskov Substitution
(any provider can replace another).
"""

import json
import re
import time
from collections.abc import Callable
from typing import Any

import requests

from app.config import Settings
from app.domain import Completion, ProviderError
from app.embeddings import GeminiEmbedder, HashingEmbedder
from app.ports import ChatModel, Embedder
from app.resilience import CircuitBreaker, retry
from app.text import tokens

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
Post = Callable[..., Any]


def estimate_tokens(text: str) -> int:
    """Rough rule for English: about 4 characters per token."""
    return max(1, len(text) // 4)


def post_json(
    post: Post,
    url: str,
    headers: dict[str, str],
    body: dict[str, Any],
) -> Any:
    """One HTTP call, with errors sorted into 'try again' and 'do not'."""
    try:
        response = post(url, headers=headers, json=body, timeout=20)
    except requests.RequestException as error:
        raise ProviderError(
            "The AI service could not be reached."
        ) from error

    if response.status_code == 429 or response.status_code >= 500:
        raise ProviderError(
            f"The AI service is busy ({response.status_code})."
        )

    if response.status_code >= 400:
        raise ProviderError(
            f"The AI service refused the request ({response.status_code}).",
            retryable=False,
        )

    try:
        return response.json()
    except ValueError as error:
        raise ProviderError(
            "The AI service sent an unreadable reply."
        ) from error


class GeminiModel:
    """Google Gemini through the Interactions API."""

    def __init__(
        self,
        api_key: str,
        model: str,
        post: Post = requests.post,
    ):
        self.api_key = api_key
        self.name = model
        self.post = post

    def complete(self, system: str, user: str) -> Completion:
        data = post_json(
            self.post,
            GEMINI_URL,
            {"x-goog-api-key": self.api_key},
            {
                "model": self.name,
                "system_instruction": system,
                "input": user,
                "store": False,
            },
        )

        text = "".join(
            item.get("text", "")
            for step in data.get("steps", [])
            if step.get("type") == "model_output"
            for item in step.get("content", [])
            if item.get("type") == "text"
        ).strip()

        if not text:
            raise ProviderError(
                "The AI service sent an empty reply."
            )

        usage = data.get("usage", {})
        output = usage.get(
            "total_output_tokens", estimate_tokens(text)
        )
        output += usage.get("total_thought_tokens", 0)

        return Completion(
            text,
            usage.get(
                "total_input_tokens",
                estimate_tokens(system + user),
            ),
            output,
            self.name,
        )


class OpenAICompatibleModel:
    """Any service with an OpenAI-style chat completions URL."""

    def __init__(
        self,
        url: str,
        api_key: str,
        model: str,
        post: Post = requests.post,
    ):
        self.url = url
        self.api_key = api_key
        self.name = model
        self.post = post

    def complete(self, system: str, user: str) -> Completion:
        data = post_json(
            self.post,
            self.url,
            {"Authorization": f"Bearer {self.api_key}"},
            {
                "model": self.name,
                "temperature": 0,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            },
        )

        try:
            text = (
                data["choices"][0]["message"]["content"] or ""
            ).strip()
        except (KeyError, IndexError, TypeError) as error:
            raise ProviderError(
                "The AI service sent an unexpected reply."
            ) from error

        if not text:
            raise ProviderError(
                "The AI service sent an empty reply."
            )

        usage = data.get("usage", {})

        return Completion(
            text,
            usage.get(
                "prompt_tokens",
                estimate_tokens(system + user),
            ),
            usage.get(
                "completion_tokens",
                estimate_tokens(text),
            ),
            self.name,
        )


class OfflineModel:
    """A stand-in with no AI: free, instant and repeatable.

    It copies the best matching sentence from the sources, so every other
    part of the system can be built and tested without a key.
    """

    name = "offline-extractive"

    def __init__(self, delay_ms: int = 0):
        self.delay_ms = delay_ms

    def complete(self, system: str, user: str) -> Completion:
        if self.delay_ms:
            time.sleep(self.delay_ms / 1000)

        text = (
            self._agent(user)
            if system.startswith("AGENT")
            else self._answer(user)
        )

        return Completion(
            text,
            estimate_tokens(system + user),
            estimate_tokens(text),
            self.name,
        )

    def _answer(self, user: str) -> str:
        """Extract the best matching sentence from numbered sources."""
        question = (
            user.rsplit("<question>", 1)[-1]
            .split("</question>")[0]
            .strip()
        )

        wanted = set(tokens(question))
        best: tuple[int, str, str] = (0, "", "")

        # RAG builds sources with number="1", not id="1".
        for number, body in re.findall(
            r'<source number="(\d+)"[^>]*>(.*?)</source>',
            user,
            re.S,
        ):
            for sentence in re.split(
                r"(?<=[.!?])\s+",
                body.strip(),
            ):
                score = len(wanted & set(tokens(sentence)))

                if score > best[0]:
                    best = (score, sentence, number)

        score, sentence, number = best

        return (
            f"{sentence} [{number}]"
            if score
            else "NOT_FOUND"
        )

    def _agent(self, user: str) -> str:
        request = (
            user.split("<request>")[1]
            .split("</request>")[0]
            .strip()
        )

        lowered = request.lower()
        seen = "<observation" in user

        if "ticket" in lowered and (
            "my ticket" in lowered or "status" in lowered
        ):
            if not seen:
                return json.dumps(
                    {"tool": "list_my_tickets", "args": {}}
                )

        elif "ticket" in lowered:
            title = request[:70]
            return json.dumps(
                {
                    "tool": "create_ticket",
                    "args": {
                        "title": title,
                        "body": request,
                    },
                }
            )

        elif not seen:
            return json.dumps(
                {
                    "tool": "search_documents",
                    "args": {"query": request},
                }
            )

        observation = (
            user.rsplit("<observation", 1)[-1]
            .split(">", 1)[-1]
        )
        summary = (
            observation.split("</observation>")[0].strip()
        )

        return json.dumps(
            {"answer": summary[:400] or "I found nothing about that."}
        )


class ResilientModel:
    """Decorator: adds retries and a circuit breaker to any ChatModel."""

    def __init__(
        self,
        inner: ChatModel,
        breaker: CircuitBreaker | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self.inner = inner
        self.name = inner.name
        self.breaker = breaker or CircuitBreaker()
        self.sleep = sleep

    def complete(self, system: str, user: str) -> Completion:
        return self.breaker.call(
            lambda: retry(
                lambda: self.inner.complete(system, user),
                attempts=2,
                sleep=self.sleep,
            )
        )


def build_model(settings: Settings) -> ChatModel:
    """Factory: the only place that knows which provider is in use."""
    if settings.llm_provider == "offline":
        return OfflineModel(settings.offline_delay_ms)

    if settings.llm_provider == "gemini":
        return ResilientModel(
            GeminiModel(
                settings.llm_api_key,
                settings.llm_model,
            )
        )

    if settings.llm_provider == "openai":
        return ResilientModel(
            OpenAICompatibleModel(
                settings.llm_api_url,
                settings.llm_api_key,
                settings.llm_model,
            )
        )

    raise RuntimeError(
        f"Unknown LLM_PROVIDER: {settings.llm_provider}"
    )


def build_embedder(settings: Settings) -> Embedder:
    if settings.embedding_provider == "offline":
        return HashingEmbedder()

    if settings.embedding_provider == "gemini":
        if not settings.llm_api_key:
            raise RuntimeError(
                "LLM_API_KEY must hold your Gemini key for embeddings"
            )

        return GeminiEmbedder(
            settings.llm_api_key,
            settings.embedding_model,
        )

    raise RuntimeError(
        f"Unknown EMBEDDING_PROVIDER: {settings.embedding_provider}"
    )
