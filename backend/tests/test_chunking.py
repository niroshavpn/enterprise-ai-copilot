from app.rag.chunking import chunk_markdown, split_sections, split_text

SAMPLE = """# Leave Policy

Applies to: everyone.

## Annual Leave
Employees get 20 days.

## Sick Leave
Employees get 10 days.
"""


def test_split_sections_finds_headings():
    titles = [t for t, _ in split_sections(SAMPLE)]
    assert "Annual Leave" in titles
    assert "Sick Leave" in titles


def test_chunk_keeps_section_metadata():
    chunks = chunk_markdown(SAMPLE)
    annual = next(c for c in chunks if c.section == "Annual Leave")
    assert "20 days" in annual.content


def test_long_text_is_split_with_overlap():
    text = ("This is a sentence. " * 100).strip()
    parts = split_text(text, max_chars=200, overlap=40)
    assert len(parts) > 1
    assert all(len(p) <= 200 for p in parts)


def test_short_text_is_not_split():
    assert split_text("short text") == ["short text"]
