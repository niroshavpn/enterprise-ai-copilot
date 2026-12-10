"""Run retrieval and tool-selection evals. Exits 1 if quality is below thresholds."""

import json
import sys
from pathlib import Path

from app.agents.router import KeywordRouter
from app.db.session import get_session
from app.rag.retrieval import retrieve

THRESHOLDS = {"retrieval_hit_rate": 0.80, "tool_selection_accuracy": 0.90}
INTENT_TO_TOOL = {
    "policy": "search_policies",
    "leave_balance": "get_leave_balance",
    "create_ticket": "create_it_ticket",
}


def main() -> int:
    name = sys.argv[1] if len(sys.argv) > 1 else "dataset.json"
    data = json.loads((Path(__file__).parent / name).read_text())
    router = KeywordRouter()

    tool_ok = 0
    tool_misses = []
    for row in data:
        got = INTENT_TO_TOOL.get(router.classify(row["q"], False))
        if got == row["tool"]:
            tool_ok += 1
        else:
            tool_misses.append((row["q"], row["tool"], got))

    policy_rows = [r for r in data if "doc" in r]
    hit_ok = 0
    hit_misses = []
    with get_session() as session:
        for row in policy_rows:
            docs = [h.document for h in retrieve(session, row["q"], k=3)]
            if row["doc"] in docs:
                hit_ok += 1
            else:
                hit_misses.append((row["q"], row["doc"], docs))

    results = {
        "questions": len(data),
        "retrieval_hit_rate": round(hit_ok / len(policy_rows), 3),
        "tool_selection_accuracy": round(tool_ok / len(data), 3),
    }
    print(json.dumps(results, indent=2))
    for q, want, got in tool_misses:
        print(f"TOOL MISS: {q!r} expected {want}, got {got}")
    for q, want, docs in hit_misses:
        print(f"RETRIEVAL MISS: {q!r} expected {want}, got {docs}")

    failed = [k for k, t in THRESHOLDS.items() if results[k] < t]
    if failed:
        print(f"FAILED thresholds: {failed}")
        return 1
    print("PASSED thresholds")
    return 0


if __name__ == "__main__":
    sys.exit(main())
