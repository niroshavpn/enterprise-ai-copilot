import re
from typing import Literal, Protocol

Intent = Literal["leave_balance", "create_ticket", "confirm", "cancel", "policy"]

EMPLOYEE_RE = re.compile(r"\bE\d{4}\b", re.IGNORECASE)


class Router(Protocol):
    def classify(self, text: str, has_pending: bool) -> Intent: ...


class KeywordRouter:
    """Stand-in for an LLM router. Same interface, so a model can replace it."""

    def classify(self, text: str, has_pending: bool) -> Intent:
        t = text.lower().strip()
        if has_pending:
            if t in {"yes", "y", "confirm", "yes please", "ok", "sure"}:
                return "confirm"
            if t in {"no", "n", "cancel", "nope"}:
                return "cancel"
        if "ticket" in t or any(w in t for w in ("laptop", "vpn issue", "printer", "broken")):
            if any(w in t for w in ("open", "create", "raise", "file", "need", "ticket")):
                return "create_ticket"
        if ("balance" in t or "remaining" in t or "left" in t) and any(
            w in t for w in ("leave", "vacation", "sick", "annual", "days")
        ):
            return "leave_balance"
        return "policy"


def extract_employee_code(text: str) -> str | None:
    m = EMPLOYEE_RE.search(text)
    return m.group(0).upper() if m else None
