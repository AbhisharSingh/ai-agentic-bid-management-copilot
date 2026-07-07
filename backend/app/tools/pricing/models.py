from __future__ import annotations

from pydantic import BaseModel, Field

from backend.app.tools.explainability.models import ExplainabilityPayload


class ResourceEstimate(BaseModel):
    role: str
    days: float = Field(ge=0.0)
    rate: float = Field(ge=0.0)
    cost: float = Field(ge=0.0)


class PricingEstimate(BaseModel):
    estimated_cost: float = Field(ge=0.0)
    suggested_selling_price: float = Field(ge=0.0)
    margin: float = Field(ge=0.0, le=1.0)
    resource_estimate: list[ResourceEstimate] = Field(default_factory=list)
    pricing_risks: list[str] = Field(default_factory=list)
    commercial_assumptions: list[str] = Field(default_factory=list)
    data_missing: bool = False
    explainability: ExplainabilityPayload
