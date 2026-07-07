from __future__ import annotations

from typing import Any

from backend.app.agent.state import BidCopilotState

from .service import ExplainabilityService


def create_explainability_tool(service: ExplainabilityService | None = None):
    explainability_service = service or ExplainabilityService()

    def _tool(state: BidCopilotState, tool_input: dict[str, Any]) -> dict[str, Any]:
        del state
        payload = explainability_service.build(
            reasoning=str(tool_input.get("reasoning") or ""),
            evidence=list(tool_input.get("evidence") or []),
            supporting_documents=list(tool_input.get("supporting_documents") or []),
            recommendations=list(tool_input.get("recommendations") or []),
            confidence=(
                float(tool_input["confidence"])
                if tool_input.get("confidence") is not None
                else None
            ),
        )
        return {
            "tool_name": "explainability_tool",
            "status": "success",
            "explainability": payload.model_dump(mode="json"),
            "produced_outputs": ["explainability"],
        }

    return _tool
