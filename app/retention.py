"""A person's data: export it, erase it, and delete old text on a schedule."""

from app import repo
from app.db import Database
from app.domain import User

ERASED = "[erased]"


def export_user_data(db: Database, user: User) -> dict[str, object]:
    with db.session() as conn:

        def rows(sql: str) -> list[dict]:
            return [dict(r) for r in conn.execute(sql, (user.id,))]

        return {
            "profile": {
                "email": user.email,
                "role": user.role,
                "departments": sorted(user.departments),
            },
            "questions": rows(
                "SELECT question_masked, status, created_at FROM interactions WHERE user_id = ?"
            ),
            "feedback": rows("SELECT interaction_id, rating FROM feedback WHERE user_id = ?"),
            "tickets": rows("SELECT id, title, body, status FROM tickets WHERE user_id = ?"),
        }


def erase_user_data(db: Database, user: User, now: float) -> dict[str, int]:
    """Remove the person's text. Token counts stay, so budgets cannot be reset."""
    with db.session(write=True) as conn:
        feedback = conn.execute("DELETE FROM feedback WHERE user_id = ?", (user.id,)).rowcount
        questions = conn.execute(
            "UPDATE interactions SET question_masked = ?, user_id = ? WHERE user_id = ?",
            (ERASED, ERASED, user.id),
        ).rowcount
        tickets = conn.execute(
            "UPDATE tickets SET title = ?, body = ? WHERE user_id = ?",
            (ERASED, ERASED, user.id),
        ).rowcount
        conn.execute("DELETE FROM pending_actions WHERE user_id = ?", (user.id,))
        # The audit log keeps ids and actions only, never the erased text.
        repo.add_audit(conn, user.tenant_id, user.id, "data_erased", "", now)
    return {"questions": questions, "feedback": feedback, "tickets": tickets}


def purge_old_text(db: Database, keep_days: int, now: float) -> int:
    cutoff = now - keep_days * 86_400
    with db.session(write=True) as conn:
        return conn.execute(
            "UPDATE interactions SET question_masked = ? "
            "WHERE created_at < ? AND question_masked != ?",
            (ERASED, cutoff, ERASED),
        ).rowcount
