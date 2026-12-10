from pathlib import Path

from app.db.session import get_session, init_db
from app.rag.ingest import ingest_directory

if __name__ == "__main__":
    init_db()
    with get_session() as session:
        results = ingest_directory(session, Path("data/policies"))
    for name, count in results.items():
        print(f"{name}: {count} chunks")
    print(f"Total: {sum(results.values())} chunks from {len(results)} documents")
