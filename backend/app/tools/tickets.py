from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Employee, Ticket
from app.tools.leave import EmployeeNotFoundError
from app.tools.schemas import CreateTicketInput, TicketCreated, TicketPreview


def create_it_ticket(
    session: Session, args: CreateTicketInput, confirmed: bool = False
) -> TicketPreview | TicketCreated:
    """Write tool. Does nothing but return a preview until confirmed=True."""
    emp = session.scalar(select(Employee).where(Employee.employee_code == args.employee_code))
    if emp is None:
        raise EmployeeNotFoundError(f"No employee with code {args.employee_code}")

    if not confirmed:
        return TicketPreview(
            employee_code=args.employee_code,
            summary=args.summary,
            priority=args.priority,
            message=(
                f"I can open a {args.priority} IT ticket: '{args.summary}'. "
                "Reply 'yes' to confirm."
            ),
        )

    ticket = Ticket(employee_id=emp.id, summary=args.summary, priority=args.priority)
    session.add(ticket)
    session.commit()
    return TicketCreated(
        ticket_id=ticket.id,
        status=ticket.status,
        summary=ticket.summary,
        priority=ticket.priority,
    )
