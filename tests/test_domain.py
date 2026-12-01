"""Configuration and business rules."""

import pytest

from app.config import DEV_ONLY_SECRET, load_settings
from app.domain import User


@pytest.mark.req("NFR-SEC-01")
def test_production_refuses_a_weak_secret():
    for secret in ("", "short", DEV_ONLY_SECRET):
        with pytest.raises(RuntimeError):
            load_settings({"APP_ENV": "prod", "SECRET_KEY": secret})


@pytest.mark.req("NFR-SEC-01")
def test_development_invents_a_new_secret_each_time():
    assert load_settings({}).secret_key != load_settings({}).secret_key


@pytest.mark.req("NFR-MNT-02")
def test_a_missing_key_fails_at_start_not_during_a_request():
    with pytest.raises(RuntimeError, match="LLM_API_KEY"):
        load_settings({"LLM_PROVIDER": "gemini"})


@pytest.mark.req("FR-02")
def test_everyone_can_read_general_documents():
    user = User("1", "acme", "a@x.example", "employee", frozenset({"finance"}))
    assert user.readable_departments() == {"finance", "general"}
