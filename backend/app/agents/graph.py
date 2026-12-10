import json
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from app.agents.router import KeywordRouter, Router, extract_employee_code
from app.core.logging import log_event
from app.core.metrics import metrics
from app.db.models import ChatSession
from app.db.session import get_session
from app.rag.answer import build_extractive_answer
from app.rag.retrieval import retrieve
from app.tools.leave import EmployeeNotFoundError, get_leave_balance
from app.tools.schemas import CreateTicketInput, LeaveBalanceInput, TicketPreview
from app.tools.tickets import create_it_ticket


class AgentState(TypedDict, total=False):
    session_id: str
    question: str
    employee_code: str | None
    pending: dict[str, Any] | None
    intent: str
    answer: str
    citations: list[dict[str, Any]]
    tool_called: str | None


def build_graph(router: Router | None = None):
    router = router or KeywordRouter()

    def load_session(state: AgentState) -> AgentState:
        with get_session() as s:
            row = s.get(ChatSession, state["session_id"])
            pending = json.loads(row.pending_action) if row and row.pending_action else None
            code = row.employee_code if row else None
        found = extract_employee_code(state["question"])
        return {"pending": pending, "employee_code": found or code, "citations": []}

    def route(state: AgentState) -> AgentState:
        return {"intent": router.classify(state["question"], bool(state.get("pending")))}

    def policy_node(state: AgentState) -> AgentState:
        with get_session() as s:
            hits = retrieve(s, state["question"], k=4)
        result = build_extractive_answer(hits)
        return {
            "answer": result.answer,
            "citations": [c.__dict__ for c in result.citations],
            "tool_called": "search_policies",
        }

    def leave_node(state: AgentState) -> AgentState:
        code = state.get("employee_code")
        if not code:
            return {"answer": "Which employee code should I check? (for example E1001)"}
        try:
            with get_session() as s:
                out = get_leave_balance(s, LeaveBalanceInput(employee_code=code))
        except EmployeeNotFoundError:
            return {"answer": f"I could not find an employee with code {code}."}
        return {
            "answer": (
                f"{out.name} ({out.employee_code}) has {out.annual_remaining:g} annual "
                f"and {out.sick_remaining:g} sick days remaining."
            ),
            "tool_called": "get_leave_balance",
        }

    def ticket_node(state: AgentState) -> AgentState:
        code = state.get("employee_code")
        if not code:
            return {"answer": "Which employee code is this ticket for? (for example E1001)"}
        summary = state["question"].strip()[:300]
        args = CreateTicketInput(employee_code=code, summary=summary)
        try:
            with get_session() as s:
                preview = create_it_ticket(s, args, confirmed=False)
        except EmployeeNotFoundError:
            return {"answer": f"I could not find an employee with code {code}."}
        assert isinstance(preview, TicketPreview)
        return {
            "answer": preview.message,
            "pending": args.model_dump(),
            "tool_called": "create_it_ticket (awaiting confirmation)",
        }

    def confirm_node(state: AgentState) -> AgentState:
        args = CreateTicketInput(**state["pending"])
        with get_session() as s:
            created = create_it_ticket(s, args, confirmed=True)
        return {
            "answer": f"Done. Ticket #{created.ticket_id} ({created.priority}) is open.",
            "pending": None,
            "tool_called": "create_it_ticket",
        }

    def cancel_node(state: AgentState) -> AgentState:
        return {"answer": "Okay, I cancelled that request.", "pending": None}

    def save_session(state: AgentState) -> AgentState:
        with get_session() as s:
            row = s.get(ChatSession, state["session_id"]) or ChatSession(id=state["session_id"])
            row.employee_code = state.get("employee_code")
            row.pending_action = json.dumps(state["pending"]) if state.get("pending") else None
            s.add(row)
            s.commit()
        return {}

    g = StateGraph(AgentState)
    g.add_node("load_session", load_session)
    g.add_node("route", route)
    g.add_node("policy", policy_node)
    g.add_node("leave", leave_node)
    g.add_node("ticket", ticket_node)
    g.add_node("confirm", confirm_node)
    g.add_node("cancel", cancel_node)
    g.add_node("save_session", save_session)

    g.set_entry_point("load_session")
    g.add_edge("load_session", "route")
    g.add_conditional_edges(
        "route",
        lambda s: s["intent"],
        {
            "policy": "policy",
            "leave_balance": "leave",
            "create_ticket": "ticket",
            "confirm": "confirm",
            "cancel": "cancel",
        },
    )
    for node in ("policy", "leave", "ticket", "confirm", "cancel"):
        g.add_edge(node, "save_session")
    g.add_edge("save_session", END)
    return g.compile()


_graph = None


def run_agent(session_id: str, question: str) -> AgentState:
    global _graph
    if _graph is None:
        _graph = build_graph()
    state = _graph.invoke({"session_id": session_id, "question": question})
    tool = state.get("tool_called")
    if tool:
        metrics.record_tool(tool)
    log_event("agent_run", session_id=session_id, intent=state.get("intent"), tool=tool)
    return state
