import pytest
from pydantic import ValidationError

from app.db.models import Ticket
from app.db.session import get_session
from app.tools.leave import EmployeeNotFoundError, get_leave_balance
from app.tools.schemas import (
    CreateTicketInput,
    LeaveBalanceInput,
    SearchPoliciesInput,
    TicketCreated,
    TicketPreview,
)
from app.tools.search import search_policies
from app.tools.tickets import create_it_ticket


def test_leave_balance_for_alice():
    with get_session() as s:
        out = get_leave_balance(s, LeaveBalanceInput(employee_code="E1001"))
    assert out.annual_remaining == 12.5
    assert out.sick_remaining == 8


def test_unknown_employee_raises():
    with get_session() as s, pytest.raises(EmployeeNotFoundError):
        get_leave_balance(s, LeaveBalanceInput(employee_code="E9999"))


def test_bad_employee_code_rejected_by_schema():
    with pytest.raises(ValidationError):
        LeaveBalanceInput(employee_code="alice")


def test_ticket_requires_confirmation_and_writes_nothing():
    args = CreateTicketInput(employee_code="E1001", summary="Laptop will not boot")
    with get_session() as s:
        before = s.query(Ticket).count()
        result = create_it_ticket(s, args, confirmed=False)
        after = s.query(Ticket).count()
    assert isinstance(result, TicketPreview)
    assert before == after


def test_confirmed_ticket_is_created():
    args = CreateTicketInput(
        employee_code="E1001", summary="Test ticket from pytest", priority="P4"
    )
    with get_session() as s:
        result = create_it_ticket(s, args, confirmed=True)
        assert isinstance(result, TicketCreated)
        s.query(Ticket).filter(Ticket.id == result.ticket_id).delete()
        s.commit()


def test_search_policies_finds_sick_leave():
    with get_session() as s:
        hits = search_policies(s, SearchPoliciesInput(query="how many sick days do I get"))
    assert any(h.document == "Leave Policy" for h in hits)
