from fastapi.testclient import TestClient

from app.core.config import settings
from app.db.session import get_session
from app.main import app
from app.rag.retrieval import retrieve

client = TestClient(app)
HEADERS = {"X-API-Key": settings.api_key}


def test_chat_requires_api_key():
    r = client.post("/chat", json={"question": "How many sick days?"})
    assert r.status_code == 401


def test_sick_leave_question_hits_leave_policy():
    with get_session() as session:
        hits = retrieve(session, "How many sick days do I get per year?", k=3)
    assert any(h.document == "Leave Policy" for h in hits)


def test_chat_returns_citations():
    r = client.post(
        "/chat",
        json={"question": "What is the daily meal allowance when traveling?"},
        headers=HEADERS,
    )
    assert r.status_code == 200
    body = r.json()
    assert body["citations"]
    assert "[1]" in body["answer"]
