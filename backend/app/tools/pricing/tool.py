from __future__ import annotations

from typing import Any

from backend.app.agent.state import BidCopilotState

from .service import PricingService


def create_pricing_tool(service: PricingService | None = None):
    pricing_service = service or PricingService()

    def _tool(state: BidCopilotState, tool_input: dict[str, Any]) -> dict[str, Any]:
        result = pricing_service.estimate(
            opportunity_score=dict(
                tool_input.get("opportunity_score")
                or state.business_analysis.opportunity_score
                or {}
            ),
            risk_report=dict(tool_input.get("risk_report") or state.business_analysis.risk_report or {}),
            retrieved_chunks=list(tool_input.get("retrieved_chunks") or state.retrieval.retrieved_chunks),
            pricing_guidelines=dict(tool_input.get("pricing_guidelines") or {}),
            historical_projects=list(tool_input.get("historical_projects") or []),
        )
        return {
            "tool_name": "pricing_tool",
            "status": "success",
            "pricing_estimate": result.model_dump(mode="json"),
            "produced_outputs": ["pricing_estimate", "explainability"],
            "explainability": result.explainability.model_dump(mode="json"),
        }

    return _tool
