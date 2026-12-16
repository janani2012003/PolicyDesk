"""Personal information masking."""

import re

PATTERNS = [
    ("EMAIL", re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)),
    ("PAN", re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", re.IGNORECASE)),
    ("ID_NUMBER", re.compile(r"\b\d{4}\s\d{4}\s\d{4}\b")),
    ("PHONE", re.compile(r"(?<!\d)\d{5}\s?\d{5}(?!\d)")),
]


def mask_pii(text: str) -> tuple[str, dict[str, int]]:
    """Mask common personal information and count each type."""
    found: dict[str, int] = {}

    for label, pattern in PATTERNS:
        text, count = pattern.subn(f"[{label}]", text)
        if count:
            found[label] = count

    return text, found
