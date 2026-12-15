"""Split Markdown documents into searchable sections and chunks."""


def split_sections(markdown: str) -> list[tuple[str, str]]:
    """Split Markdown text using headings as section boundaries."""
    sections = []
    current_title = "General"
    current_lines = []

    for line in markdown.splitlines():
        stripped = line.strip()

        if stripped.startswith("#"):
            heading = stripped.lstrip("#").strip()

            if heading:
                if current_lines:
                    content = "\n".join(current_lines).strip()
                    if content:
                        sections.append((current_title, content))

                current_title = heading
                current_lines = []
                continue

        current_lines.append(line)

    content = "\n".join(current_lines).strip()
    if content:
        sections.append((current_title, content))

    return sections


def split_words(
    text: str, max_words: int = 120, overlap: int = 20
) -> list[str]:
    """Split text into overlapping word windows."""
    if max_words <= 0:
        raise ValueError("max_words must be positive")

    if overlap < 0 or overlap >= max_words:
        raise ValueError("overlap must be smaller than max_words")

    words = text.split()
    pieces = []
    start = 0

    while start < len(words):
        pieces.append(" ".join(words[start:start + max_words]))

        if start + max_words >= len(words):
            break

        start += max_words - overlap

    return pieces


def chunk_document(
    markdown: str, max_words: int = 120
) -> list[tuple[str, str]]:
    """Split each Markdown section into searchable chunks."""
    chunks = []

    for section, content in split_sections(markdown):
        for piece in split_words(content, max_words=max_words):
            chunks.append((section, piece))

    return chunks