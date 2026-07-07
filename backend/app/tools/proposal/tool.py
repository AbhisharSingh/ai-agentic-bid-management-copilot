from __future__ import annotations

from typing import Any

from backend.app.agent.state import BidCopilotState

from .service import ProposalService


def create_proposal_tool(service: ProposalService | None = None):
    proposal_service = service or ProposalService()

    def _tool(state: BidCopilotState, tool_input: dict[str, Any]) -> dict[str, Any]:
        result = proposal_service.generate(
            rfp_summary=dict(tool_input.get("rfp_summary") or state.business_analysis.rfp_summary or {}),
            compliance_matrix=dict(
                tool_input.get("compliance_matrix") or state.business_analysis.compliance_matrix or {}
            ),
            gap_analysis=dict(tool_input.get("gap_analysis") or state.business_analysis.gap_analysis or {}),
            risk_report=dict(tool_input.get("risk_report") or state.business_analysis.risk_report or {}),
            pricing_estimate=dict(
                tool_input.get("pricing_estimate") or state.business_analysis.pricing_estimate or {}
            ),
            retrieved_chunks=list(tool_input.get("retrieved_chunks") or state.retrieval.retrieved_chunks),
        )
        return {
            "tool_name": "proposal_tool",
            "status": "success",
            "proposal_draft": result.model_dump(mode="json"),
            "produced_outputs": ["proposal_draft", "explainability"],
            "explainability": result.explainability.model_dump(mode="json"),
        }

    return _tool
