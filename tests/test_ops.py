"""Monitoring pages."""

from dataclasses import replace

import pytest

from app.observability import Metrics
from app.services import build_services
from tests.api_helpers import client_for

LEAVE = {"question": "How many days of annual leave do I get?"}


@pytest.mark.req("NFR-OBS-02")
def test_metrics_are_hidden_without_the_token(settings, clock, services):
    assert client_for(services).get("/metrics").status_code == 404
    protected = build_services(replace(settings, metrics_token="m-token"), clock=clock)
    client = client_for(protected, "asha")
    client.post("/api/ask", json=LEAVE)
    assert client.get("/metrics").status_code == 404
    text = client.get("/metrics", headers={"Authorization": "Bearer m-token"}).text
    assert 'answers_total{status="answered"} 1' in text
    assert 'http_requests_total{route="/api/ask",status="200"} 1' in text
    assert "http_request_duration_seconds_count" in text


@pytest.mark.req("NFR-OBS-02")
def test_unknown_paths_share_one_label():
    metrics = Metrics()
    metrics.inc("x", route="other")
    metrics.inc("x", route="other")
    assert 'x{route="other"} 2' in metrics.render()


@pytest.mark.req("FR-15")
def test_operations_summary(services):
    client_for(services, "asha").post("/api/ask", json=LEAVE)
    body = client_for(services, "admin").get("/api/admin/ops").json()
    assert body["answers_24h"] == {"answered": 1}
    assert body["tokens_month"] > 0 and body["cost_usd_month"] > 0
    assert body["audit_chain_intact"] is True
