from __future__ import annotations

from .models import ExplainabilityPayload


class ExplainabilityService:
    def build(
        self,
        *,
        reasoning: str,
        evidence: list[str] | None = None,
        supporting_documents: list[str] | None = None,
        recommendations: list[str] | None = None,
        confidence: float | None = None,
    ) -> ExplainabilityPayload:
        normalized_evidence = [item for item in (evidence or []) if item]
        normalized_documents = [item for item in (supporting_documents or []) if item]
        normalized_recommendations = [item for item in (recommendations or []) if item]
        resolved_confidence = confidence
        if resolved_confidence is None:
            signal_count = sum(
                1
                for signal in (
                    bool(reasoning.strip()),
                    bool(normalized_evidence),
                    bool(normalized_documents),
                    bool(normalized_recommendations),
                )
                if signal
            )
            resolved_confidence = min(0.95, 0.45 + signal_count * 0.12)
        return ExplainabilityPayload(
            reasoning=reasoning.strip() or "Insufficient evidence to provide detailed reasoning.",
            evidence=normalized_evidence,
            confidence=round(max(0.0, min(1.0, resolved_confidence)), 2),
            supporting_documents=sorted(set(normalized_documents)),
            recommendations=normalized_recommendations,
        )
