from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class KnowledgeSearchRequest(BaseModel):
    query: str
    workspace_id: Optional[str] = None
    categories: list[str] = Field(default_factory=list)
    limit: int = 6


class RetrievedChunk(BaseModel):
    text: str
    source_doc: str
    collection: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    similarity_score: float = Field(ge=0.0, le=1.0)
    citation: str


class KnowledgeSearchResult(BaseModel):
    query: str
    retrieved_chunks: list[RetrievedChunk] = Field(default_factory=list)
    sources: list[dict[str, Any]] = Field(default_factory=list)
