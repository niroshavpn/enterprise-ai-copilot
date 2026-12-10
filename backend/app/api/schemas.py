from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    top_k: int = Field(default=4, ge=1, le=10)


class FeedbackRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=64)
    message: str = Field(min_length=1, max_length=5000)
    rating: int = Field(ge=-1, le=1)


class CitationOut(BaseModel):
    id: int
    document: str
    section: str | None
    source_path: str
    snippet: str


class ChatResponse(BaseModel):
    answer: str
    citations: list[CitationOut]


class IngestResponse(BaseModel):
    documents: int
    chunks: int


class AgentChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=64)
    message: str = Field(min_length=1, max_length=1000)


class AgentChatResponse(BaseModel):
    answer: str
    citations: list[CitationOut]
    tool_called: str | None = None
    awaiting_confirmation: bool = False
