from __future__ import annotations

import re

from backend.app.tools.explainability import ExplainabilityService

from .exceptions import PricingEstimationError
from .models import PricingEstimate, ResourceEstimate


class PricingService:
    BASE_ROLE_DAYS = {
        "Program Manager": 20,
        "Solution Architect": 24,
        "Business Analyst": 18,
        "Application Engineer": 55,
        "Data Engineer": 32,
        "DevOps Engineer": 25,
        "QA Engineer": 28,
        "Support Engineer": 18,
    }

    def __init__(self, explainability_service: ExplainabilityService | None = None) -> None:
        self._explainability_service = explainability_service or ExplainabilityService()

    def estimate(
        self,
        *,
        opportunity_score: dict,
        risk_report: dict,
        retrieved_chunks: list[dict] | None = None,
        pricing_guidelines: dict | None = None,
        historical_projects: list[dict] | None = None,
    ) -> PricingEstimate:
        recommendation = str(opportunity_score.get("recommendation") or "").upper()
        if recommendation != "GO":
            raise PricingEstimationError("Pricing can only run when Opportunity recommendation is GO")

        guideline_rates = dict((pricing_guidelines or {}).get("role_daily_rate") or {})
        default_margin = (pricing_guidelines or {}).get("default_margin")
        chunk_rates, chunk_margin, citations = self._extract_pricing_inputs(retrieved_chunks or [])

        if not guideline_rates:
            guideline_rates = chunk_rates
        if default_margin is None:
            default_margin = chunk_margin

        normalized_margin = self._normalize_margin(default_margin)
        risk_level = str(risk_report.get("overall_risk_level") or "MEDIUM").upper()
        adjusted_margin = self._adjust_margin(normalized_margin, risk_level)

        complexity_factor = self._complexity_factor(opportunity_score, risk_report)
        resource_estimates = self._resource_estimate(guideline_rates, complexity_factor)
        estimated_cost = round(sum(item.cost for item in resource_estimates), 2)
        suggested_price = round(estimated_cost / max(0.01, 1 - adjusted_margin), 2)
        data_missing = not guideline_rates or default_margin is None

        pricing_risks = self._pricing_risks(risk_report, data_missing)
        historical_count = len(historical_projects or [])
        assumptions = [
            "Rates are based on internal pricing guideline references.",
            "Scope remains aligned with analyzed RFP requirements.",
            "Third-party licenses and taxes are excluded unless explicitly provided.",
        ]
        if historical_count:
            assumptions.append(
                f"Benchmarking considered {historical_count} similar historical project(s)."
            )

        explainability = self._explainability_service.build(
            reasoning=(
                "Pricing is derived from GO-qualified opportunity data, risk-adjusted margin guidance, "
                "and role-based effort estimation."
            ),
            evidence=[
                f"Opportunity score: {opportunity_score.get('overall_opportunity_score', 'n/a')}",
                f"Overall risk level: {risk_level}",
                f"Complexity factor: {complexity_factor}",
            ],
            supporting_documents=citations,
            recommendations=[
                "Validate high-risk commercial assumptions with finance before submission.",
                "Re-baseline effort if clarification responses materially change scope.",
            ],
            confidence=0.58 if data_missing else 0.84,
        )

        return PricingEstimate(
            estimated_cost=estimated_cost,
            suggested_selling_price=suggested_price,
            margin=adjusted_margin,
            resource_estimate=resource_estimates,
            pricing_risks=pricing_risks,
            commercial_assumptions=assumptions,
            data_missing=data_missing,
            explainability=explainability,
        )

    @staticmethod
    def _normalize_margin(margin: float | int | str | None) -> float:
        if margin is None:
            return 0.24
        value = float(margin)
        if value > 1:
            value = value / 100
        return max(0.18, min(0.4, value))

    @staticmethod
    def _adjust_margin(margin: float, risk_level: str) -> float:
        if risk_level == "HIGH":
            margin += 0.04
        elif risk_level == "LOW":
            margin -= 0.02
        return round(max(0.18, min(0.4, margin)), 3)

    @staticmethod
    def _complexity_factor(opportunity_score: dict, risk_report: dict) -> float:
        score = float(opportunity_score.get("overall_opportunity_score") or 70)
        base = 1.1 if score >= 75 else 1.25
        risk_score = float(risk_report.get("overall_risk_score") or 3.0)
        return round(base + max(0.0, (risk_score - 2.5) * 0.08), 2)

    def _resource_estimate(self, role_rates: dict[str, float], complexity_factor: float) -> list[ResourceEstimate]:
        estimates: list[ResourceEstimate] = []
        for role, base_days in self.BASE_ROLE_DAYS.items():
            days = round(base_days * complexity_factor, 1)
            rate = float(role_rates.get(role) or 0.0)
            cost = round(days * rate, 2)
            estimates.append(ResourceEstimate(role=role, days=days, rate=rate, cost=cost))
        return estimates

    @staticmethod
    def _pricing_risks(risk_report: dict, data_missing: bool) -> list[str]:
        risks: list[str] = []
        for category in risk_report.get("categories", []):
            level = str(category.get("level") or "LOW").upper()
            if level in {"MEDIUM", "HIGH"}:
                risks.append(
                    f"{category.get('name', 'Risk')}: {category.get('recommendation', 'Mitigation required')}"
                )
        if data_missing:
            risks.append("Pricing guideline inputs are incomplete; estimates require commercial validation.")
        return risks

    @staticmethod
    def _extract_pricing_inputs(retrieved_chunks: list[dict]) -> tuple[dict[str, float], float | None, list[str]]:
        role_rates: dict[str, float] = {}
        default_margin: float | None = None
        supporting_documents: list[str] = []
        for chunk in retrieved_chunks:
            text = str(chunk.get("text") or "")
            if "pricing" not in text.lower() and "rate" not in text.lower():
                continue
            citation = str(chunk.get("citation") or chunk.get("source_doc") or "")
            if citation:
                supporting_documents.append(citation)
            for line in text.splitlines():
                matched_rate = re.findall(r"\|\s*([^|]+?)\s*\|\s*(\d{4,7})\s*\|", line)
                for role, rate in matched_rate:
                    role_rates[role.strip()] = float(rate)
                matched_margin = re.findall(r"(\d{2})\s*to\s*(\d{2})\s*percent", line.lower())
                if matched_margin and default_margin is None:
                    low, high = matched_margin[0]
                    default_margin = (float(low) + float(high)) / 200
        return role_rates, default_margin, supporting_documents
