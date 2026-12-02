from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

ChatMessageText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=2, max_length=1000)
]


class ChatRequest(BaseModel):
    session_id: int | None = None  # None = nouvelle conversation
    message: ChatMessageText


class SourceRead(BaseModel):
    title: str
    source: str | None = None
    score: float


class ChatResponse(BaseModel):
    session_id: int
    answer: str
    sources: list[SourceRead]
    fallback: bool  # true : aucune information fiable (proposer une réclamation)
    mode: str  # "llm", "extractive" ou "none"


class ChatMessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    content: str
    sources: list[SourceRead] | None
    created_at: datetime


class ChatSessionRead(BaseModel):
    id: int
    created_at: datetime
    title: str
    message_count: int


class ChatSessionDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    messages: list[ChatMessageRead]
