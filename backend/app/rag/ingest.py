from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Chunk, Document
from app.rag.chunking import chunk_markdown
from app.rag.embeddings import embed_texts

CATEGORY_BY_PREFIX = {"hr": "hr", "it": "it", "fin": "finance"}


def _title_and_category(path: Path, text: str) -> tuple[str, str]:
    first_line = text.splitlines()[0] if text else path.stem
    title = first_line.lstrip("# ").strip() or path.stem
    prefix = path.stem.split("-")[0]
    return title, CATEGORY_BY_PREFIX.get(prefix, "general")


def ingest_file(session: Session, path: Path) -> int:
    """Ingest one Markdown file. Replaces the document if it already exists."""
    text = path.read_text(encoding="utf-8")
    title, category = _title_and_category(path, text)

    existing = session.scalar(select(Document).where(Document.title == title))
    if existing:
        session.delete(existing)
        session.flush()

    chunks = chunk_markdown(text)
    vectors = embed_texts([c.content for c in chunks])

    doc = Document(title=title, category=category, source_path=str(path.name))
    doc.chunks = [
        Chunk(chunk_index=i, section=c.section, content=c.content, embedding=v)
        for i, (c, v) in enumerate(zip(chunks, vectors, strict=True))
    ]
    session.add(doc)
    session.commit()
    return len(chunks)


def ingest_directory(session: Session, directory: Path) -> dict[str, int]:
    results: dict[str, int] = {}
    for path in sorted(directory.glob("*.md")):
        results[path.name] = ingest_file(session, path)
    return results
