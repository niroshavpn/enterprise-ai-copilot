from dataclasses import dataclass

from app.rag.retrieval import Hit

MAX_DISTANCE = 0.75  # above this, the match is too weak to answer from


@dataclass
class Citation:
    id: int
    document: str
    section: str | None
    source_path: str
    snippet: str


@dataclass
class Answer:
    answer: str
    citations: list[Citation]


def build_extractive_answer(hits: list[Hit]) -> Answer:
    """No-LLM mode: return the best passages with numbered citations."""
    good = [h for h in hits if h.distance <= MAX_DISTANCE]
    if not good:
        return Answer(
            answer="I could not find this in the company policies.",
            citations=[],
        )

    citations: list[Citation] = []
    lines: list[str] = []
    for i, h in enumerate(good[:3], start=1):
        body = h.content.split("\n", 1)[-1].strip()
        citations.append(
            Citation(
                id=i,
                document=h.document,
                section=h.section,
                source_path=h.source_path,
                snippet=body,
            )
        )
        lines.append(f"{body} [{i}]")
    return Answer(answer="\n\n".join(lines), citations=citations)
