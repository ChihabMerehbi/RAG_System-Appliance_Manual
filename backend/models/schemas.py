# backend/models/schemas.py

from pydantic import BaseModel
from typing import List, Optional


class UploadManualResponse(BaseModel):
    manual_id: str
    filename: str
    num_chunks: int
    status: str


class AskRequest(BaseModel):
    manual_id: str
    question: str
    top_k: Optional[int] = 5


class SourceChunk(BaseModel):
    manual_id: str
    chunk_id: int
    page: Optional[int] = None
    preview: str


class AskResponse(BaseModel):
    answer: str
    sources: List[SourceChunk]


class ManualsResponse(BaseModel):
    manual_ids: List[str]
