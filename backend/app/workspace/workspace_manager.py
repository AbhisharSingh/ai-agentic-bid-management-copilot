from __future__ import annotations

from backend.app.core.config import Settings, get_settings
from backend.app.core.logging import get_logger

from .workspace_models import WorkspaceContext, WorkspaceMetadata, WorkspaceSummary
from .workspace_repository import WorkspaceRepository
from .workspace_service import WorkspaceService

logger = get_logger(__name__)


class WorkspaceManager:
    def __init__(
        self,
        settings: Settings | None = None,
        service: WorkspaceService | None = None,
    ) -> None:
        app_settings = settings or get_settings()
        self._service = service or WorkspaceService(
            WorkspaceRepository(settings=app_settings)
        )

    def create_workspace(
        self,
        name: str,
        description: str | None = None,
    ) -> WorkspaceMetadata:
        metadata = self._service.create_workspace(name, description)
        logger.info("Workspace Created: %s", metadata.workspace_id)
        return metadata

    def open_workspace(self, workspace_id: str) -> WorkspaceMetadata:
        metadata = self._service.open_workspace(workspace_id)
        logger.info("Workspace Opened: %s", workspace_id)
        return metadata

    def list_workspaces(self) -> list[WorkspaceSummary]:
        return self._service.list_workspaces()

    def delete_workspace(self, workspace_id: str) -> None:
        self._service.delete_workspace(workspace_id)
        logger.info("Workspace Deleted: %s", workspace_id)

    def archive_workspace(self, workspace_id: str) -> WorkspaceMetadata:
        metadata = self._service.archive_workspace(workspace_id)
        logger.info("Workspace Archived: %s", workspace_id)
        return metadata

    def switch_workspace(self, workspace_id: str) -> WorkspaceMetadata:
        metadata = self._service.switch_workspace(workspace_id)
        logger.info("Workspace Switched: %s", workspace_id)
        return metadata

    def validate_workspace(self, workspace_id: str) -> bool:
        return self._service.validate_workspace(workspace_id)

    def get_workspace_context(self, workspace_id: str) -> WorkspaceContext:
        return self._service.get_workspace_context(workspace_id)
