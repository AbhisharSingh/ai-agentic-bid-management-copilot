from __future__ import annotations

from backend.app.core.logging import get_logger

from .exceptions import ComplianceError
from .models import ComplianceMatrix, ComplianceRequirement, ComplianceStatus

logger = get_logger(__name__)


class ComplianceService:
    REQUIREMENT_FIELDS = (
        "deliverables",
        "eligibility_criteria",
        "evaluation_criteria",
        "mandatory_certifications",
        "mandatory_documents",
        "support_requirements",
        "commercial_terms",
    )

    def generate(
        self,
        rfp_summary: dict,
        retrieved_chunks: list[dict] | None = None,
    ) -> ComplianceMatrix:
        requirements = self._requirements_from(rfp_summary)
        if not requirements:
            raise ComplianceError("RFP summary does not contain requirements")
        evidence_corpus = retrieved_chunks or []
        rows = [
            self._evaluate_requirement(requirement, evidence_corpus)
            for requirement in requirements
        ]
        score = self._score(rows)
        logger.info("Compliance matrix generated with score %.2f", score)
        return ComplianceMatrix(
            requirements=rows,
            overall_compliance_score=score,
            summary=f"{score:.1f}% of requirements have sufficient or partial evidence.",
            source_fields=list(self.REQUIREMENT_FIELDS),
            metadata={"requirement_count": len(rows)},
        )

    def _requirements_from(self, rfp_summary: dict) -> list[str]:
        requirements: list[str] = []
        for field in self.REQUIREMENT_FIELDS:
            value = rfp_summary.get(field)
            if isinstance(value, list):
                requirements.extend(str(item) for item in value if str(item).strip())
            elif value:
                requirements.append(str(value))
        seen: set[str] = set()
        unique = []
        for requirement in requirements:
            key = requirement.lower()
            if key not in seen:
                seen.add(key)
                unique.append(requirement)
        return unique

    @staticmethod
    def _evaluate_requirement(requirement: str, evidence_corpus: list[dict]) -> ComplianceRequirement:
        lower_requirement = requirement.lower()
        keywords = {
            word.strip(".,:;()")
            for word in lower_requirement.split()
            if len(word.strip(".,:;()")) > 3
        }
        evidence: list[str] = []
        for chunk in evidence_corpus:
            text = str(chunk.get("text") or "").lower()
            if keywords and sum(1 for keyword in keywords if keyword in text) >= max(1, min(2, len(keywords))):
                citation = str(chunk.get("citation") or chunk.get("source_doc") or "retrieved evidence")
                evidence.append(citation)
        if evidence:
            return ComplianceRequirement(
                requirement=requirement,
                status=ComplianceStatus.MET,
                confidence=0.85,
                evidence=evidence[:3],
                suggested_action="Reference the cited company evidence in the response.",
            )
        if any(term in lower_requirement for term in ("iso", "cmmi", "soc", "security", "support", "sla")):
            return ComplianceRequirement(
                requirement=requirement,
                status=ComplianceStatus.PARTIAL,
                confidence=0.55,
                missing_evidence=[requirement],
                suggested_action="Attach proof or retrieve a stronger supporting document.",
            )
        return ComplianceRequirement(
            requirement=requirement,
            status=ComplianceStatus.NOT_MET,
            confidence=0.4,
            missing_evidence=[requirement],
            suggested_action="Assign an owner to confirm capability or prepare a clarification.",
        )

    @staticmethod
    def _score(rows: list[ComplianceRequirement]) -> float:
        values = {
            ComplianceStatus.MET: 1.0,
            ComplianceStatus.PARTIAL: 0.5,
            ComplianceStatus.NOT_MET: 0.0,
        }
        return round(sum(values[row.status] for row in rows) / len(rows) * 100, 1)
