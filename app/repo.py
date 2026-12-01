"""All SQL for users, documents, interactions and the audit log lives here.

Rule: every query that reads business data filters by tenant_id, and document
queries filter by department BEFORE any ranking happens.
"""

import hashlib
import json
import sqlite3

from app.domain import Chunk, User


def _user(row: sqlite3.Row) -> User:
    departments = frozenset(d for d in row["departments"].split(",") if d)
    return User(row["id"], row["tenant_id"], row["email"], row["role"], departments)


def add_tenant(conn: sqlite3.Connection, tenant_id: str, name: str) -> None:
    conn.execute("INSERT OR IGNORE INTO tenants VALUES (?, ?)", (tenant_id, name))


def add_user(conn: sqlite3.Connection, user: User, password_hash: str) -> None:
    conn.execute(
        "INSERT INTO users (id, tenant_id, email, password_hash, role, departments) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            user.id,
            user.tenant_id,
            user.email.lower(),
            password_hash,
            user.role,
            ",".join(sorted(user.departments)),
        ),
    )


def get_user(conn: sqlite3.Connection, user_id: str) -> User | None:
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return _user(row) if row else None


def get_login_row(conn: sqlite3.Connection, email: str) -> tuple[User, sqlite3.Row] | None:
    row = conn.execute("SELECT * FROM users WHERE email = ?", (email.lower(),)).fetchone()
    return (_user(row), row) if row else None


def set_login_state(
    conn: sqlite3.Connection, user_id: str, failed: int, locked_until: float
) -> None:
    conn.execute(
        "UPDATE users SET failed_logins = ?, locked_until = ? WHERE id = ?",
        (failed, locked_until, user_id),
    )


def list_documents(conn: sqlite3.Connection, user: User) -> list[sqlite3.Row]:
    clause, params = _access_filter(user)
    return conn.execute(
        f"SELECT d.id, d.title, d.department, d.version FROM documents d "
        f"WHERE {clause} ORDER BY d.title",
        params,
    ).fetchall()


def _access_filter(user: User) -> tuple[str, list[str]]:
    """SQL condition that limits documents to what this user may read."""
    if user.role == "admin":
        return "d.tenant_id = ?", [user.tenant_id]
    departments = sorted(user.readable_departments())
    marks = ",".join("?" for _ in departments)  # only question marks go into SQL
    return f"d.tenant_id = ? AND d.department IN ({marks})", [user.tenant_id, *departments]


def readable_chunks(conn: sqlite3.Connection, user: User, embed_model: str) -> list[Chunk]:
    clause, params = _access_filter(user)
    rows = conn.execute(
        "SELECT c.id, c.doc_id, d.title, d.department, c.section, c.text, c.embedding "
        "FROM chunks c JOIN documents d ON d.tenant_id = c.tenant_id AND d.id = c.doc_id "
        f"WHERE {clause} AND c.embed_model = ? ORDER BY c.id",
        [*params, embed_model],
    ).fetchall()
    return [
        Chunk(
            row["id"],
            row["doc_id"],
            row["title"],
            row["department"],
            row["section"],
            row["text"],
            tuple(json.loads(row["embedding"])),
        )
        for row in rows
    ]


def corpus_version(conn: sqlite3.Connection, tenant_id: str) -> str:
    """Changes whenever any document changes. Used to expire cached answers."""
    row = conn.execute(
        "SELECT COUNT(*) AS n, COALESCE(SUM(version), 0) AS v, "
        "COALESCE(MAX(updated_at), 0) AS t FROM documents WHERE tenant_id = ?",
        (tenant_id,),
    ).fetchone()
    return f"{row['n']}-{row['v']}-{row['t']}"


def add_audit(
    conn: sqlite3.Connection,
    tenant_id: str,
    actor_id: str,
    action: str,
    detail: str,
    now: float,
) -> None:
    """Append to the hash chain. Call inside a write session."""
    last = conn.execute("SELECT hash FROM audit_log ORDER BY seq DESC LIMIT 1").fetchone()
    prev = last["hash"] if last else "start"
    digest = _audit_hash(prev, tenant_id, actor_id, action, detail, now)
    conn.execute(
        "INSERT INTO audit_log "
        "(tenant_id, actor_id, action, detail, created_at, prev_hash, hash) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (tenant_id, actor_id, action, detail, now, prev, digest),
    )


def _audit_hash(*parts: object) -> str:
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def verify_audit_chain(conn: sqlite3.Connection) -> bool:
    """False if any row was edited or removed from the middle of the log."""
    prev = "start"
    for row in conn.execute("SELECT * FROM audit_log ORDER BY seq"):
        expected = _audit_hash(
            prev,
            row["tenant_id"],
            row["actor_id"],
            row["action"],
            row["detail"],
            row["created_at"],
        )
        if row["prev_hash"] != prev or row["hash"] != expected:
            return False
        prev = row["hash"]
    return True
