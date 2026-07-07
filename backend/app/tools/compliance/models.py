from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ComplianceStatus(str, Enum):
    MET = "MET"
    PARTIAL = "PARTIAL"
    NOT_MET = "NOT_MET"


class ComplianceRequirement(BaseModel):
    requirement: str
    status: ComplianceStatus
    confidence: float = Field(ge=0.0, le=1.0)
    evidence: list[str] = Field(default_factory=list)
    missing_evidence: list[str] = Field(default_factory=list)
    suggested_action: str


class ComplianceMatrix(BaseModel):
    requirements: list[ComplianceRequirement]
    overall_compliance_score: float = Field(ge=0.0, le=100.0)
    summary: str
    source_fields: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
