from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class RagQuery(BaseModel):
    question: str = Field(..., min_length=4, max_length=2000)
    filters: Optional[Dict[str, str]] = None
    top_k: Optional[int] = Field(default=None, ge=1, le=12)
    score_threshold: Optional[float] = Field(default=None, ge=-1.0, le=1.0)


class RagSource(BaseModel):
    chunk_id: Optional[str]
    source: Optional[str]
    score: Optional[float]
    metadata: Dict[str, Any] = Field(default_factory=dict)


class RagAnswer(BaseModel):
    answer: str
    sources: List[RagSource]
    usage: Optional[Dict[str, Any]] = None


class RagRefreshRequest(BaseModel):
    token: str
    paths: Optional[List[str]] = None
    vector_path: Optional[str] = None


class RagStatus(BaseModel):
    vector_path: str
    document_count: int
    chunk_count: int
    manifest: Dict[str, Any]


__all__ = ['RagQuery', 'RagAnswer', 'RagSource', 'RagRefreshRequest', 'RagStatus']
