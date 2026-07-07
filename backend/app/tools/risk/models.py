from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class RiskCategory(BaseModel):
    name: str
    score: float = Field(ge=1.0, le=5.0)
    level: RiskLevel
    reasoning: str
    recommendation: str


class RiskReport(BaseModel):
    categories: list[RiskCategory]
    overall_risk_score: float = Field(ge=1.0, le=5.0)
    overall_risk_level: RiskLevel
    recommendations: list[str] = Field(default_factory=list)
