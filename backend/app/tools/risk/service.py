from __future__ import annotations

from backend.app.core.logging import get_logger

from .exceptions import RiskAnalysisError
from .models import RiskCategory, RiskLevel, RiskReport

logger = get_logger(__name__)


class RiskService:
    WEIGHTS = {
        "Technical Risk": 0.18,
        "Commercial Risk": 0.14,
        "Legal Risk": 0.12,
        "Timeline Risk": 0.14,
        "Delivery Risk": 0.14,
        "Operational Risk": 0.10,
        "Financial Risk": 0.10,
        "Customer Dependency": 0.08,
    }

    def assess(
        self,
        rfp_summary: dict,
        compliance_matrix: dict,
        gap_analysis: dict | None = None,
    ) -> RiskReport:
        if not rfp_summary:
            raise RiskAnalysisError("RFP summary is required for risk assessment")
        if not compliance_matrix:
            raise RiskAnalysisError("Compliance matrix is required for risk assessment")

        compliance_score = float(compliance_matrix.get("overall_compliance_score") or 0)
        high_gaps = int((gap_analysis or {}).get("high_severity_count") or 0)
        categories = [
            self._category("Technical Risk", self._technical_score(compliance_score, high_gaps), "Solution complexity and capability fit."),
            self._category("Commercial Risk", self._keyword_score(rfp_summary, ("penalty", "liability", "commercial_terms"), 2.2), "Commercial obligations and penalties."),
            self._category("Legal Risk", self._keyword_score(rfp_summary, ("contract", "liability", "termination"), 2.0), "Contractual and legal exposure."),
            self._category("Timeline Risk", self._timeline_score(rfp_summary), "Timeline realism and deadline pressure."),
            self._category("Delivery Risk", min(5.0, 1.8 + high_gaps * 0.4), "Delivery readiness based on identified gaps."),
            self._category("Operational Risk", self._keyword_score(rfp_summary, ("support", "sla", "operations"), 1.8), "Support and operations obligations."),
            self._category("Financial Risk", self._keyword_score(rfp_summary, ("payment", "milestone", "advance"), 1.8), "Payment structure and cash flow exposure."),
            self._category("Customer Dependency", self._dependency_score(rfp_summary), "Client dependency and external decision risk."),
        ]
        overall = round(sum(category.score * self.WEIGHTS[category.name] for category in categories), 1)
        report = RiskReport(
            categories=categories,
            overall_risk_score=overall,
            overall_risk_level=self._level(overall),
            recommendations=[
                category.recommendation
                for category in categories
                if category.level in {RiskLevel.MEDIUM, RiskLevel.HIGH}
            ],
        )
        logger.info("Risk report generated with score %.1f", overall)
        return report

    @classmethod
    def _category(cls, name: str, score: float, reasoning: str) -> RiskCategory:
        rounded = round(max(1.0, min(5.0, score)), 1)
        level = cls._level(rounded)
        return RiskCategory(
            name=name,
            score=rounded,
            level=level,
            reasoning=reasoning,
            recommendation=cls._recommendation(name, level),
        )

    @staticmethod
    def _technical_score(compliance_score: float, high_gaps: int) -> float:
        return 1.2 + (100 - compliance_score) / 35 + high_gaps * 0.3

    @staticmethod
    def _keyword_score(rfp_summary: dict, fields: tuple[str, ...], base: float) -> float:
        text = " ".join(str(rfp_summary.get(field, "")) for field in fields).lower()
        signal_count = sum(1 for word in ("penalty", "liability", "strict", "sla", "withhold", "termination") if word in text)
        return base + signal_count * 0.45

    @staticmethod
    def _timeline_score(rfp_summary: dict) -> float:
        text = " ".join(str(rfp_summary.get(field, "")) for field in ("timeline", "submission_deadline")).lower()
        if any(term in text for term in ("urgent", "immediate", "30 days", "4 weeks")):
            return 4.0
        if text:
            return 2.5
        return 3.2

    @staticmethod
    def _dependency_score(rfp_summary: dict) -> float:
        dependencies = rfp_summary.get("dependencies") or []
        return min(5.0, 1.8 + len(dependencies) * 0.35)

    @staticmethod
    def _level(score: float) -> RiskLevel:
        if score <= 2.0:
            return RiskLevel.LOW
        if score <= 3.5:
            return RiskLevel.MEDIUM
        return RiskLevel.HIGH

    @staticmethod
    def _recommendation(name: str, level: RiskLevel) -> str:
        if level == RiskLevel.LOW:
            return f"Monitor {name.lower()} during bid governance."
        if level == RiskLevel.MEDIUM:
            return f"Create mitigation actions for {name.lower()} before submission."
        return f"Escalate {name.lower()} for leadership review before proceeding."
