from __future__ import annotations

from typing import Any

from backend.app.agent.state import BidCopilotState

from .service import GapAnalysisService


def create_gap_tool(service: GapAnalysisService | None = None):
    gap_service = service or GapAnalysisService()

    def _tool(state: BidCopilotState, tool_input: dict[str, Any]) -> dict[str, Any]:
        compliance_matrix = dict(
            tool_input.get("compliance_matrix") or state.business_analysis.compliance_matrix or {}
        )
        result = gap_service.analyze(compliance_matrix)
        return {
            "tool_name": "gap_tool",
            "status": "success",
            "gap_analysis": result.model_dump(mode="json"),
            "produced_outputs": ["gap_analysis"],
        }

    return _tool
