"""A small safety net against committing keys. Also turn on GitHub secret scanning."""

import re
import sys
from pathlib import Path

PATTERNS = {
    "Google API key": r"AIza[0-9A-Za-z_\-]{35}",
    "Groq key": r"gsk_[A-Za-z0-9]{40,}",
    "OpenAI-style key": r"\bsk-[A-Za-z0-9_\-]{32,}",
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "filled .env value": r"^(SECRET_KEY|LLM_API_KEY|METRICS_TOKEN|DEMO_PASSWORD)=\S{8,}",
}
SKIP_FOLDERS = {".git", ".venv", "var", "reports", "node_modules", "dist", "__pycache__"}


def scan(root: Path) -> list[str]:
    findings = []
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if not path.is_file() or SKIP_FOLDERS & set(relative.parts) or path.name == ".env":
            continue  # .env is ignored by git; everything else gets checked
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            for label, pattern in PATTERNS.items():
                if re.search(pattern, line):  # report the place, never the value
                    findings.append(f"{relative}:{number}: {label}")
    return findings


def main() -> None:
    findings = scan(Path(sys.argv[1] if len(sys.argv) > 1 else "."))
    print("\n".join(findings) or "No secrets found.")
    sys.exit(1 if findings else 0)


if __name__ == "__main__":
    main()
