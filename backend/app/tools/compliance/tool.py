from __future__ import annotations

from typing import Any

from backend.app.agent.state import BidCopilotState

from .service import ComplianceService


def create_compliance_tool(service: ComplianceService | None = None):
    compliance_service = service or ComplianceService()

    def _tool(state: BidCopilotState, tool_input: dict[str, Any]) -> dict[str, Any]:
        rfp_summary = dict(tool_input.get("rfp_summary") or state.business_analysis.rfp_summary or {})
        retrieved_chunks = list(tool_input.get("retrieved_chunks") or state.retrieval.retrieved_chunks)
        result = compliance_service.generate(rfp_summary, retrieved_chunks)
        return {
            "tool_name": "compliance_tool",
            "status": "success",
            "compliance_matrix": result.model_dump(mode="json"),
            "produced_outputs": ["compliance_matrix"],
        }

    return _tool
