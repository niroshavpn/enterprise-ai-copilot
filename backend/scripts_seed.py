from sqlalchemy import select

from app.db.models import Employee, LeaveBalance
from app.db.session import get_session, init_db

EMPLOYEES = [
    ("E1001", "Alice Johnson", "alice.johnson@acme.example", "Engineering", 20, 7.5, 10, 2),
    ("E1002", "Bob Martinez", "bob.martinez@acme.example", "Finance", 20, 14, 10, 0),
    ("E1003", "Carol Singh", "carol.singh@acme.example", "HR", 20, 3, 10, 1),
    ("E1004", "David Chen", "david.chen@acme.example", "Sales", 20, 18.5, 10, 4),
]

if __name__ == "__main__":
    init_db()
    with get_session() as session:
        for code, name, email, dept, annual, annual_used, sick, sick_used in EMPLOYEES:
            if session.scalar(select(Employee).where(Employee.employee_code == code)):
                continue
            emp = Employee(employee_code=code, name=name, email=email, department=dept)
            emp.leave_balances = [
                LeaveBalance(leave_type="annual", entitled_days=annual, used_days=annual_used),
                LeaveBalance(leave_type="sick", entitled_days=sick, used_days=sick_used),
            ]
            session.add(emp)
        session.commit()
    print("Seeded employees.")
