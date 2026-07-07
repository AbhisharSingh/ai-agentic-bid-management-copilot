from __future__ import annotations

from typing import Any

from backend.app.agent.state import BidCopilotState

from .service import OpportunityService


def create_opportunity_tool(service: OpportunityService | None = None):
    opportunity_service = service or OpportunityService()

    def _tool(state: BidCopilotState, tool_input: dict[str, Any]) -> dict[str, Any]:
        result = opportunity_service.calculate(
            compliance_matrix=dict(tool_input.get("compliance_matrix") or state.business_analysis.compliance_matrix or {}),
            risk_report=dict(tool_input.get("risk_report") or state.business_analysis.risk_report or {}),
            retrieved_chunks=list(tool_input.get("retrieved_chunks") or state.retrieval.retrieved_chunks),
            rfp_summary=dict(tool_input.get("rfp_summary") or state.business_analysis.rfp_summary or {}),
        )
        return {
            "tool_name": "opportunity_tool",
            "status": "success",
            "opportunity_score": result.model_dump(mode="json"),
            "produced_outputs": ["opportunity_score"],
        }

    return _tool
