from __future__ import annotations

from backend.app.tools.explainability import ExplainabilityService

from .exceptions import ClarificationQuestionError
from .models import ClarificationPriority, ClarificationQuestion, ClarificationQuestionSet


class ClarificationQuestionService:
    def __init__(self, explainability_service: ExplainabilityService | None = None) -> None:
        self._explainability_service = explainability_service or ExplainabilityService()

    def generate(
        self,
        *,
        rfp_summary: dict,
        compliance_matrix: dict,
        gap_analysis: dict,
        risk_report: dict,
    ) -> ClarificationQuestionSet:
        if not rfp_summary:
            raise ClarificationQuestionError("RFP summary is required")
        if not compliance_matrix:
            raise ClarificationQuestionError("Compliance matrix is required")
        if not gap_analysis:
            raise ClarificationQuestionError("Gap analysis is required")
        if not risk_report:
            raise ClarificationQuestionError("Risk report is required")

        questions: list[ClarificationQuestion] = []
        evidence: list[str] = []
        supporting_documents: list[str] = []

        for requirement in compliance_matrix.get("requirements", []):
            status = str(requirement.get("status") or "").upper()
            if status not in {"PARTIAL", "NOT_MET"}:
                continue
            req_name = str(requirement.get("requirement") or "this requirement")
            questions.append(
                ClarificationQuestion(
                    question=f"Can the client confirm acceptance criteria and evidence needed for '{req_name}'?",
                    priority=(
                        ClarificationPriority.HIGH if status == "NOT_MET" else ClarificationPriority.MEDIUM
                    ),
                    category="Compliance",
                    reason=f"Current status is {status}, and evidence is incomplete.",
                    expected_impact="Reduces qualification ambiguity and improves compliance confidence.",
                )
            )
            evidence.extend(requirement.get("missing_evidence", []))
            supporting_documents.extend(requirement.get("evidence", []))

        for gap in gap_analysis.get("gaps", []):
            severity = str(gap.get("severity") or "LOW").upper()
            req_name = str(gap.get("requirement") or "gap item")
            questions.append(
                ClarificationQuestion(
                    question=f"Is '{req_name}' mandatory at contract award or can it be phased post-award?",
                    priority=ClarificationPriority.HIGH if severity == "HIGH" else ClarificationPriority.MEDIUM,
                    category="Gap Closure",
                    reason=str(gap.get("impact") or "Gap has delivery impact."),
                    expected_impact="Improves mitigation planning and bid feasibility.",
                )
            )
            evidence.append(str(gap.get("recommendation") or ""))

        for risk in risk_report.get("categories", []):
            level = str(risk.get("level") or "LOW").upper()
            if level not in {"MEDIUM", "HIGH"}:
                continue
            questions.append(
                ClarificationQuestion(
                    question=f"Can the client clarify acceptable controls for {risk.get('name', 'identified risk')}?",
                    priority=ClarificationPriority.HIGH if level == "HIGH" else ClarificationPriority.MEDIUM,
                    category="Risk",
                    reason=str(risk.get("reasoning") or "Risk requires mitigation details."),
                    expected_impact="Enables commercial and delivery safeguards before submission.",
                )
            )
            evidence.append(str(risk.get("recommendation") or ""))

        deduped_questions = self._dedupe_questions(questions)[:10]
        confidence = min(0.95, 0.55 + min(4, len(deduped_questions)) * 0.08)
        explainability = self._explainability_service.build(
            reasoning=(
                "Clarification questions are derived from unmet compliance items, high-impact gaps, "
                "and medium/high risk categories to reduce bid uncertainty."
            ),
            evidence=[item for item in evidence if item],
            supporting_documents=supporting_documents,
            recommendations=[
                "Send high-priority questions during the formal clarification window.",
                "Align responses with compliance owners before proposal finalization.",
            ],
            confidence=confidence,
        )
        return ClarificationQuestionSet(questions=deduped_questions, explainability=explainability)

    @staticmethod
    def _dedupe_questions(questions: list[ClarificationQuestion]) -> list[ClarificationQuestion]:
        seen: set[str] = set()
        deduped: list[ClarificationQuestion] = []
        for question in questions:
            key = question.question.lower().strip()
            if key in seen:
                continue
            seen.add(key)
            deduped.append(question)
        return deduped
