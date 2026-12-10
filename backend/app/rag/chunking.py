import re
from dataclasses import dataclass


@dataclass
class ChunkData:
    section: str | None
    content: str


def split_sections(markdown: str) -> list[tuple[str | None, str]]:
    """Split a Markdown document into (section_title, text) pairs on '## ' headings."""
    sections: list[tuple[str | None, str]] = []
    current_title: str | None = None
    current_lines: list[str] = []

    for line in markdown.splitlines():
        match = re.match(r"^##\s+(.*)", line)
        if match:
            if current_lines:
                sections.append((current_title, "\n".join(current_lines).strip()))
            current_title = match.group(1).strip()
            current_lines = []
        elif line.startswith("# ") and current_title is None:
            continue  # skip the document title line
        else:
            current_lines.append(line)

    if current_lines:
        sections.append((current_title, "\n".join(current_lines).strip()))

    return [(t, c) for t, c in sections if c]


def split_text(text: str, max_chars: int = 800, overlap: int = 100) -> list[str]:
    """Split long text into overlapping windows, preferring sentence boundaries."""
    if len(text) <= max_chars:
        return [text]

    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        if end < len(text):
            boundary = text.rfind(". ", start, end)
            if boundary > start + max_chars // 2:
                end = boundary + 1
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def chunk_markdown(markdown: str, max_chars: int = 800, overlap: int = 100) -> list[ChunkData]:
    chunks: list[ChunkData] = []
    for title, body in split_sections(markdown):
        for piece in split_text(body, max_chars=max_chars, overlap=overlap):
            content = f"{title}\n{piece}" if title else piece
            chunks.append(ChunkData(section=title, content=content))
    return chunks
