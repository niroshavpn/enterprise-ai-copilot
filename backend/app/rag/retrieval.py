from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Chunk, Document
from app.rag.embeddings import embed_query


@dataclass
class Hit:
    document: str
    section: str | None
    content: str
    source_path: str
    distance: float


def retrieve(session: Session, question: str, k: int = 4) -> list[Hit]:
    """Return the top-k chunks by cosine distance (smaller = more similar)."""
    qvec = embed_query(question)
    distance = Chunk.embedding.cosine_distance(qvec).label("distance")
    stmt = (
        select(Chunk, Document, distance)
        .join(Document, Document.id == Chunk.document_id)
        .order_by(distance)
        .limit(k)
    )
    return [
        Hit(
            document=doc.title,
            section=chunk.section,
            content=chunk.content,
            source_path=doc.source_path,
            distance=float(dist),
        )
        for chunk, doc, dist in session.execute(stmt).all()
    ]
