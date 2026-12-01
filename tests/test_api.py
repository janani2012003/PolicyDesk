"""The web API: sign-in, security rules and errors."""

from dataclasses import replace

import pytest

from app.services import build_services
from tests.api_helpers import HEADERS, client_for
from tests.conftest import PASSWORD

LEAVE = {"question": "How many days of annual leave do I get?"}


@pytest.mark.req("FR-01")
def test_sign_in_sets_a_protected_cookie(services):
    client = client_for(services)
    reply = client.post("/api/login", json={"email": "asha@acme.example", "password": PASSWORD})
    cookie = reply.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    assert client.get("/api/me").json()["user"]["role"] == "employee"
    client.post("/api/logout")
    assert client.get("/api/me").status_code == 401


@pytest.mark.req("NFR-SEC-05")
@pytest.mark.parametrize(
    "path",
    [
        "/api/me",
        "/api/documents",
        "/api/tickets",
        "/api/me/data",
        "/api/admin/ops",
        "/api/admin/audit",
    ],
)
def test_private_pages_need_sign_in(services, path):
    assert client_for(services).get(path).status_code == 401


@pytest.mark.req("NFR-SEC-05")
def test_employees_cannot_use_admin_pages(services):
    client = client_for(services, "asha")
    for path in ("/api/admin/ops", "/api/admin/audit"):
        assert client.get(path).status_code == 403
    document = {"id": "x-doc", "title": "X", "department": "general", "body": "## A\nb"}
    assert client.post("/api/documents", json=document).status_code == 403
    assert (
        client_for(services, "admin").post("/api/documents", json=document).status_code == 201
    )


@pytest.mark.req("NFR-SEC-07")
def test_cross_site_request_is_refused(services):
    client = client_for(services, "asha")
    reply = client.post("/api/ask", json=LEAVE, headers={"X-Requested-With": "evil"})
    assert reply.status_code == 403
    assert reply.json()["error"]["code"] == "csrf_check"


@pytest.mark.req("NFR-SEC-07")
def test_security_headers_on_every_reply(services):
    reply = client_for(services).get("/healthz")
    assert "default-src 'self'" in reply.headers["content-security-policy"]
    assert reply.headers["x-content-type-options"] == "nosniff"
    assert len(reply.headers["x-request-id"]) == 16


@pytest.mark.req("NFR-SEC-06")
@pytest.mark.parametrize(
    "body",
    [
        {},
        {"question": ""},
        {"question": "x" * 600},
        {"question": "hi there", "admin": True},
        {"question": 5},
    ],
)
def test_bad_input_gets_a_clear_error(services, body):
    reply = client_for(services, "asha").post("/api/ask", json=body)
    assert reply.status_code == 422
    assert reply.json()["error"]["request_id"]


@pytest.mark.req("NFR-SEC-06")
def test_huge_requests_are_refused(services):
    client = client_for(services, "asha")
    assert client.post("/api/ask", json={"question": "x" * 70_000}).status_code == 413


@pytest.mark.req("FR-03")
def test_ask_returns_answer_and_citations(services):
    body = client_for(services, "asha").post("/api/ask", json=LEAVE).json()
    assert body["status"] == "answered"
    assert body["citations"][0]["title"] == "Leave Policy"


@pytest.mark.req("NFR-SEC-04")
def test_rate_limit(settings, clock, services):
    tight = build_services(replace(settings, rate_limit_per_minute=2), clock=clock)
    client = client_for(tight, "asha")
    codes = [client.post("/api/ask", json=LEAVE).status_code for _ in range(3)]
    assert codes == [200, 200, 429]
    assert int(client.post("/api/ask", json=LEAVE).headers["retry-after"]) >= 1


@pytest.mark.req("FR-08")
def test_users_rate_only_their_own_answers(services):
    asha, farid = client_for(services, "asha"), client_for(services, "farid")
    answer = asha.post("/api/ask", json=LEAVE).json()
    vote = {"interaction_id": answer["interaction_id"], "rating": 1}
    assert farid.post("/api/feedback", json=vote).status_code == 404
    assert asha.post("/api/feedback", json=vote).status_code == 200
    assert asha.post("/api/feedback", json={**vote, "rating": 5}).status_code == 422


@pytest.mark.req("FR-02")
def test_document_list_follows_access_rights(services):
    titles = {
        d["id"] for d in client_for(services, "asha").get("/api/documents").json()["documents"]
    }
    assert "vendor-payments" not in titles and "leave-policy" in titles


@pytest.mark.req("NFR-OBS-02")
def test_health_and_readiness(services):
    client = client_for(services)
    assert client.get("/healthz").json()["status"] == "ok"
    assert client.get("/readyz").json() == {"status": "ready", "documents": 8}


@pytest.mark.req("NFR-SEC-08")
def test_server_errors_hide_details(services, monkeypatch):
    def explode(*args):
        raise RuntimeError("secret database path /var/x")

    monkeypatch.setattr(services.rag, "ask", explode)
    reply = client_for(services, "asha").post("/api/ask", json=LEAVE, headers=HEADERS)
    assert reply.status_code == 500 and "secret" not in reply.text


@pytest.mark.req("NFR-OBS-03")
def test_logs_never_contain_the_question(services, caplog):
    import logging

    logger = logging.getLogger("policydesk")
    logger.addHandler(caplog.handler)
    try:
        client_for(services, "asha").post("/api/ask", json=LEAVE)
    finally:
        logger.removeHandler(caplog.handler)
    text = " ".join(r.getMessage() + str(getattr(r, "fields", "")) for r in caplog.records)
    assert "/api/ask" in text and "annual leave" not in text and PASSWORD not in text
