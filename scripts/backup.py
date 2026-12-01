"""Back up the database and PROVE the copy can be restored (restore drill)."""

import shutil
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

from dotenv import load_dotenv

from app import repo
from app.config import load_settings
from app.db import Database

TABLES = ("users", "documents", "chunks", "interactions", "tickets", "audit_log")


def backup(source: Path, target: Path) -> None:
    """SQLite's backup API gives a consistent copy even while the app is writing."""
    target.parent.mkdir(parents=True, exist_ok=True)
    src, dst = sqlite3.connect(source), sqlite3.connect(target)
    try:
        src.backup(dst)
    finally:
        src.close()
        dst.close()


def restore_drill(copy: Path) -> dict:
    """Restore into a new place, then check it."""
    started = time.perf_counter()
    with tempfile.TemporaryDirectory() as folder:
        restored = Path(folder) / "restored.db"
        shutil.copy(copy, restored)
        with Database(str(restored)).session() as conn:
            healthy = conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            intact = repo.verify_audit_chain(conn)
            counts = {
                t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in TABLES
            }
    return {
        "integrity_ok": healthy,
        "audit_chain_intact": intact,
        "rows": counts,
        "seconds": round(time.perf_counter() - started, 3),
    }


def main() -> None:
    load_dotenv()
    source = Path(load_settings().database_path)
    if not source.exists():
        raise SystemExit("No database yet. Run: python -m scripts.seed")
    target = Path("var/backups") / f"policydesk-{time.strftime('%Y%m%d-%H%M%S')}.db"
    backup(source, target)
    result = restore_drill(target)
    print(f"backup written to {target}")
    for name, value in result.items():
        print(f"  {name}: {value}")
    sys.exit(0 if result["integrity_ok"] and result["audit_chain_intact"] else 1)


if __name__ == "__main__":
    main()
