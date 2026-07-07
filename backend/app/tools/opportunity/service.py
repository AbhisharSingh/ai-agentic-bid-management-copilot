from __future__ import annotations

from backend.app.core.logging import get_logger

from .exceptions import OpportunityScoreError
from .models import OpportunityRecommendation, OpportunityScore

logger = get_logger(__name__)


class OpportunityService:
    WEIGHTS = {
        "technical_fit": 0.20,
        "compliance": 0.25,
        "risk": 0.20,
        "historical_experience": 0.15,
        "timeline_feasibility": 0.10,
        "commercial_viability": 0.10,
    }

    def calculate(
        self,
        compliance_matrix: dict,
        risk_report: dict,
        retrieved_chunks: list[dict] | None = None,
        rfp_summary: dict | None = None,
    ) -> OpportunityScore:
        if not compliance_matrix:
            raise OpportunityScoreError("Compliance matrix is required")
        if not risk_report:
            raise OpportunityScoreError("Risk report is required")

        compliance = float(compliance_matrix.get("overall_compliance_score") or 0)
        risk = self._risk_fit(float(risk_report.get("overall_risk_score") or 5.0))
        historical_experience = self._historical_experience(retrieved_chunks or [])
        timeline_feasibility = self._timeline_feasibility(rfp_summary or {}, risk_report)
        commercial_viability = self._commercial_viability(rfp_summary or {}, risk_report)
        technical_fit = round((compliance * 0.65) + (historical_experience * 0.35), 1)

        overall = round(
            technical_fit * self.WEIGHTS["technical_fit"]
            + compliance * self.WEIGHTS["compliance"]
            + risk * self.WEIGHTS["risk"]
            + historical_experience * self.WEIGHTS["historical_experience"]
            + timeline_feasibility * self.WEIGHTS["timeline_feasibility"]
            + commercial_viability * self.WEIGHTS["commercial_viability"],
            1,
        )
        recommendation = (
            OpportunityRecommendation.GO
            if overall >= 70 and compliance >= 60 and risk >= 45
            else OpportunityRecommendation.NO_GO
        )
        confidence = self._confidence(compliance, risk, historical_experience)
        logger.info("Opportunity score calculated: %.1f", overall)
        return OpportunityScore(
            technical_fit=technical_fit,
            compliance=round(compliance, 1),
            risk=risk,
            historical_experience=historical_experience,
            timeline_feasibility=timeline_feasibility,
            commercial_viability=commercial_viability,
            overall_opportunity_score=overall,
            recommendation=recommendation,
            confidence=confidence,
            explanation=(
                f"Recommendation {recommendation.value} based on {overall:.1f} overall score, "
                f"{compliance:.1f}% compliance, and {risk:.1f}% risk-adjusted fit."
            ),
        )

    @staticmethod
    def _risk_fit(overall_risk_score: float) -> float:
        return round(max(0.0, min(100.0, (5.0 - overall_risk_score) / 4.0 * 100)), 1)

    @staticmethod
    def _historical_experience(chunks: list[dict]) -> float:
        if not chunks:
            return 35.0
        relevant = sum(
            1
            for chunk in chunks
            if any(
                term in str(chunk.get("source_doc", "")).lower()
                or term in str(chunk.get("metadata", "")).lower()
                for term in ("case", "proposal", "rfp", "methodology")
            )
        )
        return round(min(100.0, 45.0 + relevant * 12.0), 1)

    @staticmethod
    def _timeline_feasibility(rfp_summary: dict, risk_report: dict) -> float:
        timeline = str(rfp_summary.get("timeline") or "").lower()
        timeline_risk = next(
            (
                category
                for category in risk_report.get("categories", [])
                if category.get("name") == "Timeline Risk"
            ),
            {},
        )
        score = 100 - (float(timeline_risk.get("score") or 3.0) - 1) * 25
        if any(term in timeline for term in ("urgent", "immediate", "30 days")):
            score -= 15
        return round(max(0.0, min(100.0, score)), 1)

    @staticmethod
    def _commercial_viability(rfp_summary: dict, risk_report: dict) -> float:
        del rfp_summary
        commercial_risk = next(
            (
                category
                for category in risk_report.get("categories", [])
                if category.get("name") == "Commercial Risk"
            ),
            {},
        )
        return round(max(0.0, min(100.0, 100 - (float(commercial_risk.get("score") or 3.0) - 1) * 25)), 1)

    @staticmethod
    def _confidence(compliance: float, risk: float, historical_experience: float) -> float:
        evidence_strength = sum(1 for value in (compliance, risk, historical_experience) if value >= 50)
        return round(min(0.95, 0.55 + evidence_strength * 0.12), 2)
