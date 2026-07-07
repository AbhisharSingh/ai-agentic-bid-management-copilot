from __future__ import annotations

from typing import Any

from backend.app.agent.state import BidCopilotState

from .service import ReportGeneratorService


def create_report_tool(service: ReportGeneratorService | None = None):
    report_service = service or ReportGeneratorService()

    def _tool(state: BidCopilotState, tool_input: dict[str, Any]) -> dict[str, Any]:
        result = report_service.generate(
            rfp_summary=dict(tool_input.get("rfp_summary") or state.business_analysis.rfp_summary or {}),
            compliance_matrix=dict(
                tool_input.get("compliance_matrix") or state.business_analysis.compliance_matrix or {}
            ),
            risk_report=dict(tool_input.get("risk_report") or state.business_analysis.risk_report or {}),
            opportunity_score=dict(
                tool_input.get("opportunity_score") or state.business_analysis.opportunity_score or {}
            ),
            pricing_estimate=dict(
                tool_input.get("pricing_estimate") or state.business_analysis.pricing_estimate or {}
            ),
            proposal_draft=dict(tool_input.get("proposal_draft") or state.business_analysis.proposal_draft or {}),
            output_formats=list(tool_input.get("output_formats") or ["markdown", "json"]),
        )
        return {
            "tool_name": "report_tool",
            "status": "success",
            "report_bundle": result.model_dump(mode="json"),
            "produced_outputs": ["report_bundle", "explainability"],
            "explainability": result.explainability.model_dump(mode="json"),
        }

    return _tool
