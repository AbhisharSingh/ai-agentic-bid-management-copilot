from __future__ import annotations

from typing import Any

from backend.app.agent.state import BidCopilotState
from backend.app.ingestion.ingestion_models import ParsedDocument

from .models import RFPAnalysisInput
from .service import RFPAnalysisService


def create_rfp_tool(service: RFPAnalysisService | None = None):
    analyzer = service or RFPAnalysisService()

    def _tool(state: BidCopilotState, tool_input: dict[str, Any]) -> dict[str, Any]:
        parsed_payload = tool_input.get("parsed_document") or {}
        if isinstance(parsed_payload, ParsedDocument):
            parsed_payload = parsed_payload.model_dump(mode="python")
        active_rfp = state.documents.active_rfp or tool_input.get("active_rfp") or "uploaded_rfp"
        text = str(
            parsed_payload.get("text")
            or tool_input.get("document_text")
            or f"Request for Proposal document selected for analysis: {active_rfp}"
        )
        document_name = str(
            parsed_payload.get("document_name")
            or tool_input.get("document_name")
            or active_rfp
        )
        result = analyzer.analyze(
            RFPAnalysisInput(
                document_name=document_name,
                text=text,
                structured_json=dict(parsed_payload.get("structured_json") or {}),
            )
        )
        return {
            "tool_name": "rfp_tool",
            "status": "success",
            "rfp_summary": result.model_dump(mode="json"),
            "produced_outputs": ["rfp_summary"],
        }

    return _tool
