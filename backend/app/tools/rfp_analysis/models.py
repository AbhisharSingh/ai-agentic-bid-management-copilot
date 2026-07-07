from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class RFPAnalysisInput(BaseModel):
    document_name: str
    text: str
    structured_json: dict[str, Any] = Field(default_factory=dict)


class RFPAnalysis(BaseModel):
    client: Optional[str] = None
    industry: Optional[str] = None
    project_name: Optional[str] = None
    business_goals: list[str] = Field(default_factory=list)
    scope: list[str] = Field(default_factory=list)
    deliverables: list[str] = Field(default_factory=list)
    timeline: Optional[str] = None
    submission_deadline: Optional[str] = None
    eligibility_criteria: list[str] = Field(default_factory=list)
    evaluation_criteria: list[str] = Field(default_factory=list)
    mandatory_certifications: list[str] = Field(default_factory=list)
    mandatory_documents: list[str] = Field(default_factory=list)
    commercial_terms: list[str] = Field(default_factory=list)
    penalty_clauses: list[str] = Field(default_factory=list)
    payment_terms: list[str] = Field(default_factory=list)
    support_requirements: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    source_document: str
    confidence: float = Field(default=0.7, ge=0.0, le=1.0)
