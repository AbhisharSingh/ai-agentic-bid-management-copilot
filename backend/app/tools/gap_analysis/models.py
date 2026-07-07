from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class GapType(str, Enum):
    MISSING_CERTIFICATION = "MISSING_CERTIFICATION"
    MISSING_DOCUMENT = "MISSING_DOCUMENT"
    MISSING_CAPABILITY = "MISSING_CAPABILITY"
    MISSING_EXPERIENCE = "MISSING_EXPERIENCE"


class GapSeverity(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class GapItem(BaseModel):
    requirement: str
    gap_type: GapType
    severity: GapSeverity
    impact: str
    owner: str
    recommendation: str


class GapAnalysis(BaseModel):
    gaps: list[GapItem] = Field(default_factory=list)
    summary: str
    high_severity_count: int = 0
