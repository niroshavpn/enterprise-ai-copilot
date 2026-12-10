from pathlib import Path

from fastapi import APIRouter, Depends

from app.agents.graph import run_agent
from app.api.auth import require_api_key
from app.api.schemas import (
    AgentChatRequest,
    AgentChatResponse,
    ChatRequest,
    ChatResponse,
    CitationOut,
    FeedbackRequest,
    IngestResponse,
)
from app.db.models import ChatMessage, Feedback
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


@router.post("/feedback")
def feedback(req: FeedbackRequest) -> dict[str, str]:
    with get_session() as s:
        s.add(Feedback(session_id=req.session_id, message=req.message, rating=req.rating))
        s.commit()
    return {"status": "saved"}


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    with get_session() as session:
        hits = retrieve(session, req.question, k=req.top_k)
    result = build_extractive_answer(hits)
    return ChatResponse(
        answer=result.answer,
        citations=[CitationOut(**c.__dict__) for c in result.citations],
    )


@router.post("/agent/chat", response_model=AgentChatResponse)
def agent_chat(req: AgentChatRequest) -> AgentChatResponse:
    state = run_agent(req.session_id, req.message)
    with get_session() as s:
        s.add(ChatMessage(session_id=req.session_id, role="user", content=req.message))
        s.add(ChatMessage(session_id=req.session_id, role="assistant", content=state["answer"]))
        s.commit()
    return AgentChatResponse(
        answer=state["answer"],
        citations=[CitationOut(**c) for c in state.get("citations", [])],
        tool_called=state.get("tool_called"),
        awaiting_confirmation=bool(state.get("pending")),
    )
