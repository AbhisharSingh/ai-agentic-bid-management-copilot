from __future__ import annotations

from typing import Any

from backend.app.agent.state import BidCopilotState

from .service import RiskService


def create_risk_tool(service: RiskService | None = None):
    risk_service = service or RiskService()

    def _tool(state: BidCopilotState, tool_input: dict[str, Any]) -> dict[str, Any]:
        result = risk_service.assess(
            rfp_summary=dict(tool_input.get("rfp_summary") or state.business_analysis.rfp_summary or {}),
            compliance_matrix=dict(tool_input.get("compliance_matrix") or state.business_analysis.compliance_matrix or {}),
            gap_analysis=dict(tool_input.get("gap_analysis") or state.business_analysis.gap_analysis or {}),
        )
        return {
            "tool_name": "risk_tool",
            "status": "success",
            "risk_report": result.model_dump(mode="json"),
            "produced_outputs": ["risk_report"],
        }

    return _tool
