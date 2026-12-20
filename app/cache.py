"""In-memory TTL cache for RAG answers."""

import hashlib
import json
import time
from collections import OrderedDict
from collections.abc import Callable
from typing import Any


def cache_key(*parts: object) -> str:
    """Create a stable hash from all cache key components."""
    raw = json.dumps(parts, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class TTLCache:
    """A small in-memory cache with expiration and size limits."""

    def __init__(
        self,
        ttl_seconds: float,
        max_items: int = 1000,
        clock: Callable[[], float] = time.monotonic,
    ):
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        if max_items <= 0:
            raise ValueError("max_items must be positive")

        self.ttl_seconds = ttl_seconds
        self.max_items = max_items
        self.clock = clock
        self._items: OrderedDict[str, tuple[float, Any]] = OrderedDict()

    def get(self, key: str) -> Any | None:
        """Return a cached value if it has not expired."""
        item = self._items.get(key)
        if item is None:
            return None

        expires_at, value = item
        if self.clock() >= expires_at:
            del self._items[key]
            return None

        self._items.move_to_end(key)
        return value

    def put(self, key: str, value: Any) -> None:
        """Store a value and evict the oldest item when full."""
        self._items.pop(key, None)
        self._items[key] = (self.clock() + self.ttl_seconds, value)

        while len(self._items) > self.max_items:
            self._items.popitem(last=False)

    def clear(self) -> None:
        """Remove every cached item."""
        self._items.clear()
