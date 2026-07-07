from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field

from backend.app.tools.explainability.models import ExplainabilityPayload


class ReportType(str, Enum):
    EXECUTIVE_SUMMARY = "executive_summary"
    COMPLIANCE = "compliance"
    RISK = "risk"
    OPPORTUNITY = "opportunity"
    PRICING = "pricing"
    PROPOSAL = "proposal"
    GO_NO_GO = "go_no_go"


class ReportFormat(str, Enum):
    MARKDOWN = "markdown"
    JSON = "json"


class ReportArtifact(BaseModel):
    report_type: ReportType
    format: ReportFormat
    content: str


class ReportBundle(BaseModel):
    artifacts: list[ReportArtifact] = Field(default_factory=list)
    pdf_export_supported: bool = False
    explainability: ExplainabilityPayload
