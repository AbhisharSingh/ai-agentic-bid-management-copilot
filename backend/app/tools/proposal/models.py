from __future__ import annotations

from pydantic import BaseModel, Field

from backend.app.tools.explainability.models import ExplainabilityPayload


class ProposalDraft(BaseModel):
    executive_summary: str
    about_company: str
    understanding_of_requirements: str
    technical_solution: str
    architecture: str
    implementation_plan: str
    deliverables: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    support_model: str
    value_proposition: str
    proposal_outline: list[str] = Field(default_factory=list)
    explainability: ExplainabilityPayload
