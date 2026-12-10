from sqlalchemy.orm import Session

from app.rag.retrieval import Hit, retrieve
from app.tools.schemas import SearchPoliciesInput


def search_policies(session: Session, args: SearchPoliciesInput) -> list[Hit]:
    return retrieve(session, args.query, k=args.top_k)
