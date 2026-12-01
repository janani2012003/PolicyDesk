"""Traceability: which test proves which requirement?

Reads requirement rows from docs/PRD.md and @pytest.mark.req marks from tests/.
Exit code 1 if a requirement whose proof is 'Test' has no test.
"""

import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROW = re.compile(r"^\|\s*((?:FR|NFR-[A-Z]+)-\d\d)\s*\|(.*)\|\s*$")


def requirements(text: str) -> dict[str, str]:
    """Return {id: proof}, where proof is the last column of the table row."""
    found = {}
    for line in text.splitlines():
        match = ROW.match(line)
        if match:
            found[match[1]] = match[2].split("|")[-1].strip()
    return found


def tests_by_requirement(folder: Path) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for path in sorted(folder.glob("test_*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.FunctionDef):
                continue
            for mark in node.decorator_list:
                if (
                    isinstance(mark, ast.Call)
                    and getattr(mark.func, "attr", "") == "req"
                    and mark.args
                ):
                    key = ast.literal_eval(mark.args[0])
                    found.setdefault(key, []).append(f"{path.name}::{node.name}")
    return found


def main() -> None:
    wanted = requirements((ROOT / "docs" / "PRD.md").read_text(encoding="utf-8"))
    proven = tests_by_requirement(ROOT / "tests")
    lines = ["| Requirement | Proof | Tests |", "| --- | --- | --- |"]
    for key, proof in wanted.items():
        tests = proven.get(key, [])
        lines.append(f"| {key} | {proof} | {len(tests)} |")
    missing = [k for k, proof in wanted.items() if proof == "Test" and k not in proven]
    unknown = sorted(set(proven) - set(wanted))
    out = ROOT / "reports"
    out.mkdir(exist_ok=True)
    detail = [f"{k}: {', '.join(proven.get(k, [])) or '-'}" for k in wanted]
    (out / "traceability.md").write_text(
        "\n".join(lines + ["", *detail]) + "\n", encoding="utf-8"
    )
    tested = sum(k in proven for k in wanted)
    other = sum(proof != "Test" for proof in wanted.values())
    print(
        f"{len(wanted)} requirements, {tested} with automated tests, {other} proven another way"
    )
    print("missing tests:", ", ".join(missing) or "none")
    print("tests naming unknown requirements:", ", ".join(unknown) or "none")
    sys.exit(1 if missing or unknown else 0)


if __name__ == "__main__":
    main()
