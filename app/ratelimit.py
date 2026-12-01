"""Token bucket rate limiter (one server). Use Redis when there are many servers."""

import math
import threading
import time
from collections.abc import Callable


class RateLimiter:
    def __init__(self, per_minute: int, clock: Callable[[], float] = time.monotonic):
        self.capacity = float(per_minute)
        self.refill_per_second = per_minute / 60
        self.clock = clock
        self._buckets: dict[str, tuple[float, float]] = {}  # key -> (tokens, last seen)
        self._lock = threading.Lock()

    def check(self, key: str) -> int:
        """0 means allowed. Otherwise, the number of seconds to wait."""
        with self._lock:
            now = self.clock()
            if len(self._buckets) > 10_000:  # forget idle keys, so memory stays bounded
                self._buckets = {k: v for k, v in self._buckets.items() if now - v[1] < 60}
            tokens, last = self._buckets.get(key, (self.capacity, now))
            tokens = min(self.capacity, tokens + (now - last) * self.refill_per_second)
            if tokens >= 1:
                self._buckets[key] = (tokens - 1, now)
                return 0
            self._buckets[key] = (tokens, now)
            return math.ceil((1 - tokens) / self.refill_per_second)
