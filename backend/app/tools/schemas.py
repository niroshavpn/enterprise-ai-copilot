from typing import Literal

from pydantic import BaseModel, Field


class LeaveBalanceInput(BaseModel):
    employee_code: str = Field(pattern=r"^E\d{4}$", description="e.g. E1001")


class LeaveBalanceOutput(BaseModel):
    employee_code: str
    name: str
    annual_remaining: float
    sick_remaining: float


class CreateTicketInput(BaseModel):
    employee_code: str = Field(pattern=r"^E\d{4}$")
    summary: str = Field(min_length=5, max_length=300)
    priority: Literal["P1", "P2", "P3", "P4"] = "P3"


class TicketPreview(BaseModel):
    """Returned when a write is requested but not yet confirmed."""

    requires_confirmation: bool = True
    employee_code: str
    summary: str
    priority: str
    message: str


class TicketCreated(BaseModel):
    ticket_id: int
    status: str
    summary: str
    priority: str


class SearchPoliciesInput(BaseModel):
    query: str = Field(min_length=3, max_length=1000)
    top_k: int = Field(default=3, ge=1, le=10)
