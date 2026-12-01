"""Passwords, login lock, tokens and roles."""

import pytest

from app import security
from app.domain import AuthError, Forbidden
from tests.conftest import PASSWORD

EMAIL = "asha@acme.example"


@pytest.mark.req("NFR-SEC-03")
def test_password_is_stored_as_a_salted_hash():
    first, second = security.hash_password("secret"), security.hash_password("secret")
    assert "secret" not in first and first != second
    assert security.verify_password("secret", first)
    assert not security.verify_password("Secret", first)
    assert not security.verify_password("secret", "not-a-hash")


@pytest.mark.req("FR-01")
def test_wrong_password_and_unknown_email_look_the_same(services, clock):
    messages = set()
    for email in (EMAIL, "nobody@acme.example"):
        with pytest.raises(AuthError) as error:
            security.authenticate(services.db, email, "wrong", clock())
        messages.add(error.value.message)
    assert len(messages) == 1


@pytest.mark.req("NFR-SEC-04")
def test_account_locks_after_five_failures_then_opens(services, clock):
    for _ in range(security.MAX_FAILED_LOGINS):
        with pytest.raises(AuthError):
            security.authenticate(services.db, EMAIL, "wrong", clock())
    with pytest.raises(AuthError):  # even the right password is refused now
        security.authenticate(services.db, EMAIL, PASSWORD, clock())
    clock.now += security.LOCK_SECONDS + 1
    assert security.authenticate(services.db, EMAIL, PASSWORD, clock()).email == EMAIL


@pytest.mark.req("FR-01")
def test_token_works_until_it_expires(services, users, settings):
    import time

    token = security.issue_token(users["asha"], settings.secret_key, time.time(), 30)
    assert security.user_from_token(services.db, token, settings.secret_key).id == "u-asha"
    old = security.issue_token(users["asha"], settings.secret_key, time.time() - 3600, 30)
    for bad in (old, token + "x", "nonsense"):
        with pytest.raises(AuthError):
            security.user_from_token(services.db, bad, settings.secret_key)


@pytest.mark.req("NFR-SEC-05")
def test_role_check(users):
    security.require_role(users["admin"], "admin")
    with pytest.raises(Forbidden):
        security.require_role(users["asha"], "admin")
