"""Support tickets. The same request sent twice creates only one ticket."""

import secrets
import sqlite3
from collections.abc import Callable

from app import repo
from app.db import Database
from app.domain import Invalid, User
from app.privacy import mask_pii

Classifier = Callable[[str], tuple[str, float]]


class TicketService:
    def __init__(
        self, db: Database, clock: Callable[[], float], classify: Classifier | None = None
    ):
        self.db, self.clock, self.classify = db, clock, classify

    def create(self, user: User, title: str, body: str, key: str) -> dict[str, object]:
        with self.db.session(write=True) as conn:
            return self.create_in(conn, user, title, body, key)

    def create_in(
        self, conn: sqlite3.Connection, user: User, title: str, body: str, key: str
    ) -> dict[str, object]:
        """Use inside a transaction the caller already opened."""
        title, body = " ".join(title.split()), body.strip()
        if not 5 <= len(title) <= 80 or not 10 <= len(body) <= 1000:
            raise Invalid("Title needs 5 to 80 characters and details 10 to 1000.")
        if not 8 <= len(key) <= 80:
            raise Invalid("An idempotency key of 8 to 80 characters is needed.")
        title, body = mask_pii(title)[0], mask_pii(body)[0]
        category = self.classify(f"{title}. {body}")[0] if self.classify else "needs_review"
        inserted = conn.execute(
            "INSERT INTO tickets (id, tenant_id, user_id, title, body, category, "
            "idempotency_key, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT (tenant_id, user_id, idempotency_key) DO NOTHING",
            (
                "T-" + secrets.token_hex(4),
                user.tenant_id,
                user.id,
                title,
                body,
                category,
                key,
                self.clock(),
            ),
        ).rowcount
        row = conn.execute(
            "SELECT id, title, category, status FROM tickets "
            "WHERE tenant_id = ? AND user_id = ? AND idempotency_key = ?",
            (user.tenant_id, user.id, key),
        ).fetchone()
        if inserted:
            repo.add_audit(
                conn, user.tenant_id, user.id, "ticket_created", row["id"], self.clock()
            )
        return {**dict(row), "created": bool(inserted)}

    def list_for(self, user: User) -> list[dict[str, object]]:
        """Employees see their own tickets. Support and admins see the organisation's."""
        sql = "SELECT id, title, category, status FROM tickets WHERE tenant_id = ?"
        params = [user.tenant_id]
        if user.role == "employee":
            sql += " AND user_id = ?"
            params.append(user.id)
        with self.db.session() as conn:
            rows = conn.execute(sql + " ORDER BY created_at DESC LIMIT 50", params)
            return [dict(row) for row in rows]
