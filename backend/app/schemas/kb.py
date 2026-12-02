from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

KbTitle = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=3, max_length=200)
]
KbContent = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=20, max_length=20000)
]


class KbDocumentCreate(BaseModel):
    title: KbTitle
    content: KbContent


class KbDocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    source: str | None
    created_at: datetime


class ReindexResult(BaseModel):
    documents: int
    chunks: int
    mode: str
    duration_ms: int
