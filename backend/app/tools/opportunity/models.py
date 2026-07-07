from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class OpportunityRecommendation(str, Enum):
    GO = "GO"
    NO_GO = "NO-GO"


class OpportunityScore(BaseModel):
    technical_fit: float = Field(ge=0.0, le=100.0)
    compliance: float = Field(ge=0.0, le=100.0)
    risk: float = Field(ge=0.0, le=100.0)
    historical_experience: float = Field(ge=0.0, le=100.0)
    timeline_feasibility: float = Field(ge=0.0, le=100.0)
    commercial_viability: float = Field(ge=0.0, le=100.0)
    overall_opportunity_score: float = Field(ge=0.0, le=100.0)
    recommendation: OpportunityRecommendation
    confidence: float = Field(ge=0.0, le=1.0)
    explanation: str
