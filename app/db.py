
"""SQLite database connection and migration management."""

from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Iterator


MIGRATIONS = Path(__file__).parent / "migrations"


class Database:
    def __init__(self, path: str):
        self.path = path

    def _connect(self) -> sqlite3.Connection:
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(
                parents=True,
                exist_ok=True,
            )

        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    @contextmanager
    def session(
        self, write: bool = False
    ) -> Iterator[sqlite3.Connection]:
        conn = self._connect()

        try:
            conn.execute(
                "BEGIN IMMEDIATE" if write else "BEGIN"
            )
            yield conn
            conn.execute("COMMIT")

        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise

        finally:
            conn.close()

    def migrate(self) -> list[str]:
        applied = []

        with self.session(write=True) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    name TEXT PRIMARY KEY,
                    applied_at REAL NOT NULL
                )
                """
            )

            # Support the previous migration tracking table.
            old_table = conn.execute(
                """
                SELECT 1 FROM sqlite_master
                WHERE type = 'table' AND name = 'schema_version'
                """
            ).fetchone()

            if old_table:
                old_versions = conn.execute(
                    "SELECT name FROM schema_version"
                ).fetchall()

                for row in old_versions:
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO schema_migrations
                        (name, applied_at)
                        VALUES (?, strftime('%s', 'now'))
                        """,
                        (row["name"],),
                    )

            migration_files = sorted(
                MIGRATIONS.glob("*.sql")
            )

            for migration in migration_files:
                name = migration.name

                existing = conn.execute(
                    """
                    SELECT 1
                    FROM schema_migrations
                    WHERE name = ?
                    """,
                    (name,),
                ).fetchone()

                if existing:
                    continue

                sql = migration.read_text(
                    encoding="utf-8"
                )
                statement = ""

                for line in sql.splitlines():
                    statement += line + "\n"

                    if sqlite3.complete_statement(statement):
                        if statement.strip():
                            conn.execute(statement)

                        statement = ""

                if statement.strip():
                    conn.execute(statement)

                conn.execute(
                    """
                    INSERT INTO schema_migrations
                    (name, applied_at)
                    VALUES (?, strftime('%s', 'now'))
                    """,
                    (name,),
                )

                applied.append(name)

        return applied
