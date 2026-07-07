from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field

from backend.app.tools.explainability.models import ExplainabilityPayload


class ClarificationPriority(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class ClarificationQuestion(BaseModel):
    question: str
    priority: ClarificationPriority
    category: str
    reason: str
    expected_impact: str


class ClarificationQuestionSet(BaseModel):
    questions: list[ClarificationQuestion] = Field(default_factory=list)
    explainability: ExplainabilityPayload
