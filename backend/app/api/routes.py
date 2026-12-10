from pathlib import Path

from fastapi import APIRouter, Depends

from app.api.auth import require_api_key
from app.api.schemas import ChatRequest, ChatResponse, CitationOut, IngestResponse
from app.db.session import get_session
from app.rag.answer import build_extractive_answer
from app.rag.ingest import ingest_directory
from app.rag.retrieval import retrieve

router = APIRouter(dependencies=[Depends(require_api_key)])

POLICY_DIR = Path(__file__).resolve().parents[2] / "data" / "policies"


@router.post("/ingest", response_model=IngestResponse)
def ingest() -> IngestResponse:
    with get_session() as session:
        results = ingest_directory(session, POLICY_DIR)
    return IngestResponse(documents=len(results), chunks=sum(results.values()))


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    with get_session() as session:
        hits = retrieve(session, req.question, k=req.top_k)
    result = build_extractive_answer(hits)
    return ChatResponse(
        answer=result.answer,
        citations=[CitationOut(**c.__dict__) for c in result.citations],
    )
