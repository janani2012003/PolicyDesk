"""Daily lab: take today's files away, rebuild them yourself, and check your work.

python -m scripts.lab start 8     move the reference files aside
python -m scripts.lab check 8     run today's tests
python -m scripts.lab compare 8   show how your files differ from the reference
python -m scripts.lab restore 8   put the reference back (your files are kept)
This file imports nothing from app/, so it works while app files are missing.
"""

import argparse
import difflib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LABS: dict[int, tuple[list[str], str]] = {
    4: (["app/capacity.py"], "tests/test_capacity.py"),
    6: (["app/config.py", "app/ports.py"], "tests/test_domain.py"),
    7: (["app/db.py", "app/repo.py"], "tests/test_repo.py"),
    8: (["app/security.py"], "tests/test_security.py"),
    9: (["app/chunking.py", "app/ingest.py"], "tests/test_ingest.py"),
    10: (["app/retrieval.py", "app/evaluation.py"], "tests/test_retrieval.py"),
    11: (["app/resilience.py"], "tests/test_providers.py"),
    12: (["app/guardrails.py", "app/privacy.py"], "tests/test_safety.py"),
    13: (["app/rag.py", "app/cache.py", "app/cost.py"], "tests/test_rag.py"),
    14: (["app/ratelimit.py", "app/main.py"], "tests/test_api.py"),
    15: (["app/ml/triage.py"], "tests/test_triage.py"),
    16: (["app/agent.py", "app/tickets.py"], "tests/test_agent.py"),
    17: (["app/mcp_server.py"], "tests/test_mcp.py"),
    18: (["web/src/styles.css"], "tests/test_web.py"),
    19: (["app/retention.py"], "tests/test_privacy.py"),
    20: (["app/jobs.py", "app/worker.py"], "tests/test_jobs.py"),
    21: (["app/observability.py", "app/api/ops.py"], "tests/test_ops.py"),
    22: (["scripts/secret_scan.py", "scripts/trace_matrix.py"], "tests/test_scripts.py"),
    23: (["scripts/backup.py"], "tests/test_scripts.py"),
}


def folder(root: Path, day: int) -> Path:
    return root / "var" / "lab" / f"day{day:02d}"


def start(root: Path, day: int) -> None:
    saved = folder(root, day) / "reference"
    if saved.exists():
        raise SystemExit("This lab is already started. Use restore first.")
    for name in LABS[day][0]:
        target = saved / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(root / name, target)
        print(f"removed {name}")


def compare(root: Path, day: int) -> None:
    saved = folder(root, day) / "reference"
    for name in LABS[day][0]:
        mine = root / name
        if not (saved / name).exists() or not mine.exists():
            print(f"{name}: nothing to compare yet")
            continue
        lines = difflib.unified_diff(
            (saved / name).read_text(encoding="utf-8").splitlines(),
            mine.read_text(encoding="utf-8").splitlines(),
            f"reference/{name}",
            f"yours/{name}",
            lineterm="",
        )
        print("\n".join(lines) or f"{name}: same as the reference")


def restore(root: Path, day: int) -> None:
    saved = folder(root, day) / "reference"
    if not saved.exists():
        raise SystemExit("This lab has not been started.")
    for name in LABS[day][0]:
        if (root / name).exists():  # keep the student's version
            mine = folder(root, day) / "mine" / name
            mine.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / name, mine)
        shutil.copy2(saved / name, root / name)
        print(f"restored {name}")
    shutil.rmtree(saved)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["start", "check", "compare", "restore"])
    parser.add_argument("day", type=int, choices=sorted(LABS))
    args = parser.parse_args()
    if args.action == "check":
        command = [sys.executable, "-m", "pytest", LABS[args.day][1]]
        sys.exit(subprocess.run(command, cwd=ROOT).returncode)
    {"start": start, "compare": compare, "restore": restore}[args.action](ROOT, args.day)


if __name__ == "__main__":
    main()
