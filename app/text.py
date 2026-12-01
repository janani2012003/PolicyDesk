"""Shared word handling for search."""

import re

STOPWORDS = frozenset(
    "a an and are as at be been but by can could do does for from get had has have how i "
    "if in is it its may me my need of on or our should so that the their them there these "
    "this to was we what when where which who why will with would you your am any about "
    "please tell many much long take per not no".split()
)


def normalise(word: str) -> str:
    """Very small stemmer: 'leaves' and 'leave' should match."""
    for suffix in ("ing", "ies", "es", "ed", "s", "e"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            stem = word[: -len(suffix)]
            return stem + "y" if suffix == "ies" else stem
    return word


def tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [normalise(w) for w in words if w not in STOPWORDS and len(w) > 1]
