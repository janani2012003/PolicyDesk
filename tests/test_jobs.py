"""The background queue."""

import pytest

from app.jobs import STALE_SECONDS, JobQueue
from app.worker import run_once
from tests.api_helpers import client_for

DOC = {
    "id": "gym-policy",
    "title": "Gym Policy",
    "department": "general",
    "body": "## Gym\nThe gym opens at 6 am.",
}


@pytest.fixture
def queue(services):
    return JobQueue(services.db, services.clock)


@pytest.mark.req("FR-14")
def test_upload_returns_at_once_and_the_worker_finishes_it(services, users, queue):
    client = client_for(services, "admin")
    reply = client.post("/api/admin/ingest-jobs", json=DOC)
    assert reply.status_code == 202
    job = f"/api/admin/jobs/{reply.json()['job_id']}"
    assert client.get(job).json()["status"] == "queued"
    assert run_once(services, queue) and not run_once(services, queue)
    assert client.get(job).json()["status"] == "done"
    assert services.rag.find(users["asha"], "when does the gym open")


@pytest.mark.req("NFR-REL-05")
def test_the_same_job_is_queued_once(queue):
    first, second = queue.enqueue("acme", "ingest", DOC), queue.enqueue("acme", "ingest", DOC)
    assert first[0] == second[0] and first[1] and not second[1]


@pytest.mark.req("NFR-REL-05")
def test_failures_back_off_then_die(services, queue, clock):
    queue.enqueue("acme", "unknown-kind", {})
    for _ in range(3):
        assert run_once(services, queue)
        assert not run_once(services, queue)  # waiting for the retry time
        clock.now += 60
    with services.db.session() as conn:
        row = conn.execute("SELECT status, attempts, last_error FROM jobs").fetchone()
    assert tuple(row) == ("dead", 3, "ValueError")


@pytest.mark.req("NFR-REL-05")
def test_a_crashed_workers_job_is_taken_again(queue, clock):
    queue.enqueue("acme", "ingest", DOC)
    assert queue.claim().attempts == 1 and queue.claim() is None
    clock.now += STALE_SECONDS + 1
    assert queue.claim().attempts == 2
