"""Helpers for tests that call the web API."""

from starlette.testclient import TestClient

from app.main import create_app
from tests.conftest import PASSWORD

HEADERS = {"X-Requested-With": "policydesk"}


def client_for(services, who: str | None = None) -> TestClient:
    client = TestClient(create_app(services), headers=HEADERS)
    if who:
        tenant = "globex" if who == "gita" else "acme"
        reply = client.post(
            "/api/login", json={"email": f"{who}@{tenant}.example", "password": PASSWORD}
        )
        assert reply.status_code == 200, reply.text
    return client
