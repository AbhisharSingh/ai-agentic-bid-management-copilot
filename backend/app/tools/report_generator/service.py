from __future__ import annotations

import json
from typing import Any

from backend.app.tools.explainability import ExplainabilityService

from .exceptions import ReportGenerationError
from .models import ReportArtifact, ReportBundle, ReportFormat, ReportType


class ReportGeneratorService:
    def __init__(self, explainability_service: ExplainabilityService | None = None) -> None:
        self._explainability_service = explainability_service or ExplainabilityService()

    def generate(
        self,
        *,
        rfp_summary: dict,
        compliance_matrix: dict,
        risk_report: dict,
        opportunity_score: dict,
        pricing_estimate: dict,
        proposal_draft: dict,
        output_formats: list[str] | None = None,
    ) -> ReportBundle:
        if not rfp_summary:
            raise ReportGenerationError("RFP summary is required to generate reports")

        formats = output_formats or [ReportFormat.MARKDOWN.value, ReportFormat.JSON.value]
        normalized_formats = [ReportFormat(fmt) for fmt in formats]

        report_payloads = self._report_payloads(
            rfp_summary=rfp_summary,
            compliance_matrix=compliance_matrix,
            risk_report=risk_report,
            opportunity_score=opportunity_score,
            pricing_estimate=pricing_estimate,
            proposal_draft=proposal_draft,
        )

        artifacts: list[ReportArtifact] = []
        for report_type, payload in report_payloads.items():
            for fmt in normalized_formats:
                content = (
                    self._to_markdown(report_type, payload)
                    if fmt == ReportFormat.MARKDOWN
                    else json.dumps(payload, indent=2, sort_keys=True)
                )
                artifacts.append(
                    ReportArtifact(
                        report_type=report_type,
                        format=fmt,
                        content=content,
                    )
                )

        explainability = self._explainability_service.build(
            reasoning=(
                "Reports compile current analysis outputs into stakeholder-ready markdown and JSON summaries, "
                "while intentionally deferring PDF export to a future milestone."
            ),
            evidence=[
                f"Compliance score: {compliance_matrix.get('overall_compliance_score', 'n/a')}",
                f"Risk score: {risk_report.get('overall_risk_score', 'n/a')}",
                f"Opportunity recommendation: {opportunity_score.get('recommendation', 'n/a')}",
            ],
            supporting_documents=[
                str(rfp_summary.get("source_document") or "rfp_summary"),
            ],
            recommendations=[
                "Review go/no-go report with leadership before final bid commitment.",
                "Use proposal report as base input for final editorial review.",
            ],
            confidence=0.84,
        )

        return ReportBundle(
            artifacts=artifacts,
            pdf_export_supported=False,
            explainability=explainability,
        )

    @staticmethod
    def _report_payloads(
        *,
        rfp_summary: dict,
        compliance_matrix: dict,
        risk_report: dict,
        opportunity_score: dict,
        pricing_estimate: dict,
        proposal_draft: dict,
    ) -> dict[ReportType, dict[str, Any]]:
        return {
            ReportType.EXECUTIVE_SUMMARY: {
                "project": rfp_summary.get("project_name"),
                "client": rfp_summary.get("client"),
                "recommendation": opportunity_score.get("recommendation"),
                "confidence": opportunity_score.get("confidence"),
            },
            ReportType.COMPLIANCE: {
                "overall_compliance_score": compliance_matrix.get("overall_compliance_score"),
                "requirements": compliance_matrix.get("requirements", []),
            },
            ReportType.RISK: {
                "overall_risk_score": risk_report.get("overall_risk_score"),
                "overall_risk_level": risk_report.get("overall_risk_level"),
                "categories": risk_report.get("categories", []),
            },
            ReportType.OPPORTUNITY: opportunity_score,
            ReportType.PRICING: pricing_estimate,
            ReportType.PROPOSAL: proposal_draft,
            ReportType.GO_NO_GO: {
                "recommendation": opportunity_score.get("recommendation", "NO-GO"),
                "confidence": opportunity_score.get("confidence"),
                "overall_opportunity_score": opportunity_score.get("overall_opportunity_score"),
                "overall_risk_level": risk_report.get("overall_risk_level"),
                "overall_compliance_score": compliance_matrix.get("overall_compliance_score"),
                "pricing_available": bool(pricing_estimate),
                "pricing_summary": {
                    "estimated_cost": pricing_estimate.get("estimated_cost"),
                    "suggested_selling_price": pricing_estimate.get("suggested_selling_price"),
                },
            },
        }

    @staticmethod
    def _to_markdown(report_type: ReportType, payload: dict[str, Any]) -> str:
        lines = [f"# {report_type.value.replace('_', ' ').title()} Report", ""]
        for key, value in payload.items():
            if isinstance(value, list):
                lines.append(f"## {key.replace('_', ' ').title()}")
                if not value:
                    lines.append("- None")
                else:
                    for item in value:
                        lines.append(f"- {item}")
                lines.append("")
            elif isinstance(value, dict):
                lines.append(f"## {key.replace('_', ' ').title()}")
                for nested_key, nested_value in value.items():
                    lines.append(f"- **{nested_key.replace('_', ' ').title()}**: {nested_value}")
                lines.append("")
            else:
                lines.append(f"- **{key.replace('_', ' ').title()}**: {value}")
        return "\n".join(lines).strip() + "\n"
