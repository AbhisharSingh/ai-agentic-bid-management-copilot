from __future__ import annotations

from typing import Any

from backend.app.agent.state import BidCopilotState

from .service import ClarificationQuestionService


def create_clarification_tool(service: ClarificationQuestionService | None = None):
    clarification_service = service or ClarificationQuestionService()

    def _tool(state: BidCopilotState, tool_input: dict[str, Any]) -> dict[str, Any]:
        result = clarification_service.generate(
            rfp_summary=dict(tool_input.get("rfp_summary") or state.business_analysis.rfp_summary or {}),
            compliance_matrix=dict(
                tool_input.get("compliance_matrix") or state.business_analysis.compliance_matrix or {}
            ),
            gap_analysis=dict(tool_input.get("gap_analysis") or state.business_analysis.gap_analysis or {}),
            risk_report=dict(tool_input.get("risk_report") or state.business_analysis.risk_report or {}),
        )
        return {
            "tool_name": "clarification_tool",
            "status": "success",
            "clarification_questions": result.model_dump(mode="json"),
            "produced_outputs": ["clarification_questions"],
        }

    return _tool
