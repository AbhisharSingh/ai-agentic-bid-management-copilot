from __future__ import annotations

from typing import Any

from backend.app.agent.state import BidCopilotState

from .models import KnowledgeSearchRequest
from .service import CompanyKnowledgeService


def create_knowledge_tool(service: CompanyKnowledgeService | None = None):
    search_service = service or CompanyKnowledgeService()

    def _tool(state: BidCopilotState, tool_input: dict[str, Any]) -> dict[str, Any]:
        request = KnowledgeSearchRequest(
            query=str(tool_input.get("query") or state.conversation.user_query or ""),
            workspace_id=str(tool_input.get("workspace_id") or state.workspace_id),
            categories=list(tool_input.get("categories") or []),
            limit=int(tool_input.get("limit") or 6),
        )
        result = search_service.search(request)
        return {
            "tool_name": "knowledge_tool",
            "status": "success",
            "retrieved_chunks": [
                chunk.model_dump(mode="json") for chunk in result.retrieved_chunks
            ],
            "retrieval_sources": result.sources,
            "produced_outputs": ["retrieved_chunks", "retrieval_sources"],
        }

    return _tool
