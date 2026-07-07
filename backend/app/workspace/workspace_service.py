from __future__ import annotations

from datetime import datetime, timezone

from backend.app.models.enums import WorkspaceStatus

from .workspace_models import WorkspaceContext, WorkspaceMetadata, WorkspaceSummary
from .workspace_repository import WorkspaceRepository, WorkspaceRepositoryError


class WorkspaceServiceError(RuntimeError):
    pass


class WorkspaceService:
    def __init__(self, repository: WorkspaceRepository) -> None:
        self._repository = repository

    def create_workspace(
        self,
        name: str,
        description: str | None = None,
    ) -> WorkspaceMetadata:
        normalized_name = name.strip()
        if not normalized_name:
            raise WorkspaceServiceError("Workspace name is required")
        if self._repository.get_by_name(normalized_name) is not None:
            raise WorkspaceServiceError(f"Workspace already exists: {normalized_name}")
        if self._repository.workspace_path(normalized_name).exists():
            raise WorkspaceServiceError(
                f"Workspace folder already exists: {normalized_name}"
            )
        return self._repository.create_workspace(normalized_name, description)

    def open_workspace(self, workspace_id: str) -> WorkspaceMetadata:
        metadata = self._repository.update_metadata(
            workspace_id=workspace_id,
            last_opened=datetime.now(timezone.utc),
        )
        if not self.validate_workspace(workspace_id):
            raise WorkspaceServiceError(f"Workspace is invalid: {workspace_id}")
        return metadata

    def list_workspaces(self) -> list[WorkspaceSummary]:
        return self._repository.list_workspaces()

    def archive_workspace(self, workspace_id: str) -> WorkspaceMetadata:
        return self._repository.update_metadata(
            workspace_id=workspace_id,
            status=WorkspaceStatus.ARCHIVED,
        )

    def delete_workspace(self, workspace_id: str) -> None:
        self._repository.delete_workspace(workspace_id)

    def switch_workspace(self, workspace_id: str) -> WorkspaceMetadata:
        if not self.validate_workspace(workspace_id):
            raise WorkspaceServiceError(f"Workspace is invalid: {workspace_id}")
        return self._repository.set_active_workspace(workspace_id)

    def validate_workspace(self, workspace_id: str) -> bool:
        try:
            metadata = self._repository.read_metadata(workspace_id)
        except (ValueError, WorkspaceRepositoryError):
            return False
        return (
            self._repository.validate_metadata(metadata)
            and self._repository.validate_folder_structure(metadata.name)
        )

    def get_workspace_context(self, workspace_id: str) -> WorkspaceContext:
        if not self.validate_workspace(workspace_id):
            raise WorkspaceServiceError(f"Workspace is invalid: {workspace_id}")
        return self._repository.load_context(workspace_id)
