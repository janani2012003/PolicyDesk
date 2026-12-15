
"""Retries and circuit breaker for reliable provider calls."""

import random
import threading
import time
from collections.abc import Callable
from typing import TypeVar

from app.domain import ProviderError

T = TypeVar("T")


def retry(
    work: Callable[[], T],
    attempts: int = 3,
    base_delay: float = 0.5,
    sleep: Callable[[float], None] = time.sleep,
) -> T:
    """Retry temporary provider failures with exponential backoff and jitter."""

    if attempts < 1:
        raise ValueError("attempts must be at least 1")

    if base_delay < 0:
        raise ValueError("base_delay cannot be negative")

    for attempt in range(1, attempts + 1):
        try:
            return work()

        except ProviderError as error:
            if not error.retryable or attempt == attempts:
                raise

            delay = base_delay * (2 ** (attempt - 1))
            delay *= random.uniform(0.5, 1.5)
            sleep(delay)

    raise RuntimeError("Unexpected retry state")


class CircuitBreaker:
    """Thread-safe circuit breaker with closed, open and half-open states."""

    def __init__(
        self,
        failure_threshold: int = 3,
        reset_seconds: float = 30,
        clock: Callable[[], float] = time.monotonic,
    ):
        if failure_threshold < 1:
            raise ValueError("failure_threshold must be at least 1")

        if reset_seconds < 0:
            raise ValueError("reset_seconds cannot be negative")

        self.failure_threshold = failure_threshold
        self.reset_seconds = reset_seconds
        self.clock = clock

        self._state = "closed"
        self._failures = 0
        self._opened_at = None
        self._trial_in_progress = False
        self._lock = threading.Lock()

    @property
    def state(self) -> str:
        """Return the current state, updating open to half-open when ready."""
        with self._lock:
            if (
                self._state == "open"
                and self.clock() - self._opened_at >= self.reset_seconds
            ):
                self._state = "half-open"

            return self._state

    def call(self, work: Callable[[], T]) -> T:
        """Run work only when the circuit allows it."""

        with self._lock:
            if (
                self._state == "open"
                and self.clock() - self._opened_at >= self.reset_seconds
            ):
                self._state = "half-open"

            if self._state == "open":
                raise ProviderError("Circuit breaker is open.")

            if self._state == "half-open":
                if self._trial_in_progress:
                    raise ProviderError("Circuit breaker trial is already running.")

                self._trial_in_progress = True

        try:
            result = work()

        except Exception:
            with self._lock:
                if self._state == "half-open":
                    self._state = "open"
                    self._opened_at = self.clock()
                    self._trial_in_progress = False

                else:
                    self._failures += 1

                    if self._failures >= self.failure_threshold:
                        self._state = "open"
                        self._opened_at = self.clock()

            raise

        else:
            with self._lock:
                self._state = "closed"
                self._failures = 0
                self._opened_at = None
                self._trial_in_progress = False

            return result
