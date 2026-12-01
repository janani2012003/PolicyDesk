"""Shared test setup. Tests use no network and no real keys."""

import time

import pytest

from app.config import Settings
from app.services import build_services
from scripts.seed import USERS, seed

PASSWORD = "Test-pass-123456"


class Clock:
    """Starts at the real time, then moves only when a test says so."""

    def __init__(self):
        self.now = time.time()  # real start, because sign-in tokens check the date

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(
        database_path=str(tmp_path / "test.db"),
        secret_key="test-secret-key-that-is-long-enough-123",
        rate_limit_per_minute=1000,
        login_limit_per_minute=1000,
    )


@pytest.fixture
def services(settings, clock):
    built = build_services(settings, clock=clock)
    seed(built, PASSWORD)
    return built


@pytest.fixture
def users() -> dict:
    """asha, farid, sunita, admin, gita -> User objects."""
    return {user.id.removeprefix("u-"): user for user in USERS}
