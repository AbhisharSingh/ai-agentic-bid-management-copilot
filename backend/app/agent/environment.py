from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field

from backend.app.core.config import Settings, get_settings
from backend.app.core.logging import get_logger
from backend.app.vector.chroma_client import create_chroma_client
from backend.app.vector.collection_manager import CollectionManager, CollectionManagerError
from backend.app.workspace.workspace_manager import WorkspaceManager

from .state import BidCopilotState

logger = get_logger(__name__)


class EnvironmentStatus(BaseModel):
    workspace_available: bool = False
    rfp_available: bool = False
    workspace_context_available: bool = False
    company_knowledge_available: bool = False
    conversation_history_available: bool = False
    required_documents_available: bool = False
    active_rfp: Optional[str] = None
    messages: list[str] = Field(default_factory=list)

    @property
    def ready(self) -> bool:
        return (
            self.workspace_available
            and self.workspace_context_available
            and self.company_knowledge_available
        )


class EnvironmentCheckNode:
    def __init__(
        self,
        workspace_manager: Optional[WorkspaceManager] = None,
        collection_manager: Optional[CollectionManager] = None,
        settings: Optional[Settings] = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._workspace_manager = workspace_manager or WorkspaceManager(
            settings=self._settings
        )
        self._collection_manager = collection_manager or CollectionManager(
            client=create_chroma_client(self._settings)
        )

    def run(self, state: BidCopilotState) -> BidCopilotState:
        logger.info("Node Execution: environment_check")
        status = self.check(state)

        patch: dict[str, Any] = {
            "execution": {
                "status": "environment_checked",
                "environment_status": status.model_dump(mode="json"),
                "warnings": list(state.execution.warnings),
            }
        }
        if status.messages:
            patch["execution"]["warnings"].extend(status.messages)

        if status.workspace_context_available:
            context = self._workspace_manager.get_workspace_context(state.workspace_id)
            patch["workspace"] = {"workspace_context": context.model_dump(mode="python")}
            patch["documents"] = {
                "active_rfp": context.active_rfp,
                "uploaded_documents": context.uploaded_documents,
                "parsed_documents": context.parsed_documents,
            }
            if context.memory_summary:
                patch["conversation"] = {
                    "conversation_summary": context.memory_summary,
                }

        return BidCopilotState.model_validate(
            self._deep_merge(state.model_dump(mode="python"), patch)
        )

    def check(self, state: BidCopilotState) -> EnvironmentStatus:
        messages: list[str] = []
        workspace_available = self._workspace_manager.validate_workspace(state.workspace_id)
        if not workspace_available:
            messages.append("Workspace is missing or invalid")

        workspace_context_available = False
        rfp_available = False
        active_rfp: Optional[str] = None
        required_documents_available = False

        if workspace_available:
            try:
                context = self._workspace_manager.get_workspace_context(state.workspace_id)
                workspace_context_available = True
                active_rfp = context.active_rfp
                rfp_available = bool(context.active_rfp)
                required_documents_available = rfp_available
                if not rfp_available:
                    messages.append("No active RFP found in workspace")
            except Exception as exc:
                logger.exception("Environment workspace context check failed")
                messages.append(f"Workspace context unavailable: {exc}")

        company_knowledge_available = self._company_knowledge_available()
        if not company_knowledge_available:
            messages.append("Company knowledge base is missing")

        conversation_history_available = bool(
            state.conversation.conversation_history
            or state.conversation.conversation_summary
        )

        status = EnvironmentStatus(
            workspace_available=workspace_available,
            rfp_available=rfp_available,
            workspace_context_available=workspace_context_available,
            company_knowledge_available=company_knowledge_available,
            conversation_history_available=conversation_history_available,
            required_documents_available=required_documents_available,
            active_rfp=active_rfp,
            messages=messages,
        )
        logger.info("State Updates: environment_status=%s", status.model_dump(mode="json"))
        return status

    def _company_knowledge_available(self) -> bool:
        try:
            collection = self._collection_manager.get(
                self._settings.company_knowledge_collection
            )
            return collection.count() > 0
        except CollectionManagerError:
            logger.warning("Company knowledge collection is not seeded")
            return False
        except Exception:
            logger.exception("Company knowledge seed verification failed")
            return False

    @classmethod
    def _deep_merge(cls, base: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
        merged = dict(base)
        for key, value in patch.items():
            if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
                merged[key] = cls._deep_merge(merged[key], value)
            else:
                merged[key] = value
        return merged
