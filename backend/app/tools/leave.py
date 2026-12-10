from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Employee
from app.tools.schemas import LeaveBalanceInput, LeaveBalanceOutput


class EmployeeNotFoundError(Exception):
    pass


def get_leave_balance(session: Session, args: LeaveBalanceInput) -> LeaveBalanceOutput:
    """Read-only: remaining annual and sick leave for one employee."""
    emp = session.scalar(select(Employee).where(Employee.employee_code == args.employee_code))
    if emp is None:
        raise EmployeeNotFoundError(f"No employee with code {args.employee_code}")

    remaining = {b.leave_type: b.entitled_days - b.used_days for b in emp.leave_balances}
    return LeaveBalanceOutput(
        employee_code=emp.employee_code,
        name=emp.name,
        annual_remaining=remaining.get("annual", 0.0),
        sick_remaining=remaining.get("sick", 0.0),
    )
