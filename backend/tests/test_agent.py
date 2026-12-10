import uuid

from sqlalchemy import delete

from app.agents.graph import run_agent
from app.agents.router import KeywordRouter, extract_employee_code
from app.db.models import ChatSession, Ticket
from app.db.session import get_session

router = KeywordRouter()


def test_router_policy_default():
    assert router.classify("How many sick days do I get?", False) == "policy"


def test_router_leave_balance():
    assert router.classify("What is my leave balance?", False) == "leave_balance"


def test_router_ticket():
    assert router.classify("Please open a ticket, my laptop is broken", False) == "create_ticket"


def test_router_confirm_only_when_pending():
    assert router.classify("yes", True) == "confirm"
    assert router.classify("yes", False) == "policy"


def test_extract_employee_code():
    assert extract_employee_code("balance for e1002 please") == "E1002"


def test_agent_leave_balance_uses_tool():
    sid = f"t-{uuid.uuid4().hex[:8]}"
    state = run_agent(sid, "What is the leave balance for E1001?")
    assert "12.5" in state["answer"]
    assert state["tool_called"] == "get_leave_balance"


def test_agent_ticket_needs_confirmation_then_writes():
    sid = f"t-{uuid.uuid4().hex[:8]}"
    with get_session() as s:
        before = s.query(Ticket).count()

    first = run_agent(sid, "Please open a ticket for E1001, my laptop is broken")
    assert first["pending"]
    with get_session() as s:
        assert s.query(Ticket).count() == before  # nothing written yet

    second = run_agent(sid, "yes")
    assert "Ticket #" in second["answer"]
    with get_session() as s:
        assert s.query(Ticket).count() == before + 1
        s.query(Ticket).filter(Ticket.summary.like("Please open a ticket for E1001%")).delete()
        s.execute(delete(ChatSession).where(ChatSession.id == sid))
        s.commit()
