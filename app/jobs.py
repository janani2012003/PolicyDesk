"""A job queue in the database: slow work happens after the request has returned."""

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass

from app.db import Database

STALE_SECONDS = 300


@dataclass(frozen=True)
class Job:
    id: int
    tenant_id: str
    kind: str
    payload: dict
    attempts: int


class JobQueue:
    def __init__(self, db: Database, clock: Callable[[], float]):
        self.db, self.clock = db, clock

    def enqueue(self, tenant_id: str, kind: str, payload: dict) -> tuple[int, bool]:
        """Return (job id, was it new). The same work is queued only once."""
        text = json.dumps(payload, sort_keys=True)
        key = hashlib.sha256(f"{kind}:{text}".encode()).hexdigest()
        with self.db.session(write=True) as conn:
            new = conn.execute(
                "INSERT INTO jobs (tenant_id, kind, payload, dedupe_key) VALUES (?, ?, ?, ?)"
                " ON CONFLICT (tenant_id, dedupe_key) DO NOTHING",
                (tenant_id, kind, text, key),
            ).rowcount
            # A finished or dead job with the same content may run again.
            conn.execute(
                "UPDATE jobs SET status = 'queued', attempts = 0, run_after = 0 "
                "WHERE tenant_id = ? AND dedupe_key = ? AND status IN ('done', 'dead')",
                (tenant_id, key),
            )
            row = conn.execute(
                "SELECT id FROM jobs WHERE tenant_id = ? AND dedupe_key = ?",
                (tenant_id, key),
            ).fetchone()
        return row["id"], bool(new)

    def claim(self) -> Job | None:
        """Take one ready job. The write lock stops two workers taking the same one."""
        now = self.clock()
        with self.db.session(write=True) as conn:
            conn.execute(  # a crashed worker's job goes back, or dies if out of attempts
                "UPDATE jobs SET status = CASE WHEN attempts >= max_attempts THEN 'dead' "
                "ELSE 'queued' END WHERE status = 'running' AND locked_at < ?",
                (now - STALE_SECONDS,),
            )
            row = conn.execute(
                "SELECT * FROM jobs WHERE status = 'queued' AND run_after <= ? "
                "ORDER BY id LIMIT 1",
                (now,),
            ).fetchone()
            if row is None:
                return None
            conn.execute(
                "UPDATE jobs SET status = 'running', attempts = attempts + 1, locked_at = ?"
                " WHERE id = ?",
                (now, row["id"]),
            )
        return Job(
            row["id"],
            row["tenant_id"],
            row["kind"],
            json.loads(row["payload"]),
            row["attempts"] + 1,
        )

    def complete(self, job_id: int) -> None:
        with self.db.session(write=True) as conn:
            conn.execute(
                "UPDATE jobs SET status = 'done', last_error = '' WHERE id = ?", (job_id,)
            )

    def fail(self, job_id: int, error: str) -> str:
        """Retry later with growing delays; after the last attempt, mark it dead."""
        with self.db.session(write=True) as conn:
            row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
            status = "dead" if row["attempts"] >= row["max_attempts"] else "queued"
            conn.execute(
                "UPDATE jobs SET status = ?, run_after = ?, last_error = ? WHERE id = ?",
                (status, self.clock() + 5 * 2 ** row["attempts"], error[:200], job_id),
            )
        return status
