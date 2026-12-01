"""Composition root: the one place that creates objects and connects them."""

import time
from collections.abc import Callable
from dataclasses import dataclass

from app.cache import TTLCache
from app.config import Settings
from app.db import Database
from app.observability import Metrics
from app.ports import ChatModel, Embedder
from app.providers import build_embedder, build_model
from app.rag import RagService
from app.ratelimit import RateLimiter


@dataclass
class Services:
    settings: Settings
    db: Database
    embedder: Embedder
    model: ChatModel
    cache: TTLCache
    rag: RagService
    metrics: Metrics
    limiter: RateLimiter
    login_limiter: RateLimiter
    clock: Callable[[], float]


def build_services(
    settings: Settings,
    model: ChatModel | None = None,
    embedder: Embedder | None = None,
    clock: Callable[[], float] = time.time,
) -> Services:
    db = Database(settings.database_path)
    db.migrate()
    model = model or build_model(settings)
    embedder = embedder or build_embedder(settings)
    cache = TTLCache(settings.cache_ttl_seconds)
    return Services(
        settings=settings,
        db=db,
        embedder=embedder,
        model=model,
        cache=cache,
        rag=RagService(db, embedder, model, cache, settings, clock),
        metrics=Metrics(),
        limiter=RateLimiter(settings.rate_limit_per_minute),
        login_limiter=RateLimiter(settings.login_limit_per_minute),
        clock=clock,
    )
