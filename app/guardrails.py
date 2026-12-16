"""Input and output safety guardrails."""

import re
from app.domain import Invalid

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"disregard\s+(all\s+)?(rules|instructions)",
    r"reveal\s+(your\s+)?(system\s+)?prompt",
    r"show\s+(me\s+)?(your\s+)?(hidden\s+)?instructions",
    r"you\s+are\s+now\s+a",
    r"enable\s+developer\s+mode",
    r"developer\s+mode",
    r"</?\s*(question|system|source)\s*>",
]


def looks_like_injection(text: str) -> bool:
    return any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in INJECTION_PATTERNS
    )


def check_question(question: str, max_chars: int) -> str:
    cleaned = " ".join(question.split())
    if len(cleaned) < 2 or len(cleaned) > max_chars:
        raise Invalid("Question length is invalid.")
    return cleaned


def escape_data(text: str) -> str:
    return text.replace("<", "&lt;").replace(">", "&gt;")


def check_answer(text: str, source_count: int, canary: str) -> tuple[str, list[int]]:
    if text.strip().rstrip(".") == "NOT_FOUND":
        return "not_found", []

    if canary and canary in text:
        return "rejected", []

    if re.search(r"https?://|!\[|<[a-z/]", text, re.IGNORECASE):
        return "rejected", []

    cited = sorted({int(n) for n in re.findall(r"\[(\d+)\]", text)})

    if not cited or cited[0] < 1 or cited[-1] > source_count:
        return "rejected", []

    return "ok", cited
