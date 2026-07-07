from __future__ import annotations

from pydantic import BaseModel, Field


class ExplainabilityPayload(BaseModel):
    reasoning: str
    evidence: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
    supporting_documents: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
