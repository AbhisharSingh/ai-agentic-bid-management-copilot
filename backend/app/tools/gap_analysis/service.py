from __future__ import annotations

from backend.app.core.logging import get_logger

from .exceptions import GapAnalysisError
from .models import GapAnalysis, GapItem, GapSeverity, GapType

logger = get_logger(__name__)


class GapAnalysisService:
    def analyze(self, compliance_matrix: dict) -> GapAnalysis:
        rows = compliance_matrix.get("requirements") or []
        if not rows:
            raise GapAnalysisError("Compliance matrix rows are required for gap analysis")

        gaps: list[GapItem] = []
        for row in rows:
            status = str(row.get("status", "")).upper()
            if status == "MET":
                continue
            requirement = str(row.get("requirement") or "Unspecified requirement")
            gap_type = self._classify(requirement)
            severity = self._severity(gap_type, status)
            gaps.append(
                GapItem(
                    requirement=requirement,
                    gap_type=gap_type,
                    severity=severity,
                    impact=self._impact(gap_type, severity),
                    owner=self._owner(gap_type),
                    recommendation=self._recommendation(gap_type, requirement),
                )
            )
        high_count = sum(1 for gap in gaps if gap.severity == GapSeverity.HIGH)
        logger.info("Gap analysis produced %s gaps", len(gaps))
        return GapAnalysis(
            gaps=gaps,
            summary=f"{len(gaps)} gaps identified; {high_count} high severity.",
            high_severity_count=high_count,
        )

    @staticmethod
    def _classify(requirement: str) -> GapType:
        lower = requirement.lower()
        if any(term in lower for term in ("iso", "cmmi", "soc", "certificate", "certification")):
            return GapType.MISSING_CERTIFICATION
        if any(term in lower for term in ("document", "proposal", "annexure", "form")):
            return GapType.MISSING_DOCUMENT
        if any(term in lower for term in ("case study", "experience", "reference", "past")):
            return GapType.MISSING_EXPERIENCE
        return GapType.MISSING_CAPABILITY

    @staticmethod
    def _severity(gap_type: GapType, status: str) -> GapSeverity:
        if status == "NOT_MET" and gap_type in {GapType.MISSING_CERTIFICATION, GapType.MISSING_CAPABILITY}:
            return GapSeverity.HIGH
        if status == "NOT_MET":
            return GapSeverity.MEDIUM
        return GapSeverity.LOW

    @staticmethod
    def _owner(gap_type: GapType) -> str:
        return {
            GapType.MISSING_CERTIFICATION: "Compliance Lead",
            GapType.MISSING_DOCUMENT: "Bid Manager",
            GapType.MISSING_CAPABILITY: "Solution Architect",
            GapType.MISSING_EXPERIENCE: "Sales Lead",
        }[gap_type]

    @staticmethod
    def _impact(gap_type: GapType, severity: GapSeverity) -> str:
        return f"{severity.value.title()} bid impact due to {gap_type.value.lower().replace('_', ' ')}."

    @staticmethod
    def _recommendation(gap_type: GapType, requirement: str) -> str:
        return {
            GapType.MISSING_CERTIFICATION: f"Validate certification evidence or request clarification for: {requirement}",
            GapType.MISSING_DOCUMENT: f"Prepare the missing submission artifact for: {requirement}",
            GapType.MISSING_CAPABILITY: f"Confirm delivery approach or partner support for: {requirement}",
            GapType.MISSING_EXPERIENCE: f"Find a matching case study or reference for: {requirement}",
        }[gap_type]
