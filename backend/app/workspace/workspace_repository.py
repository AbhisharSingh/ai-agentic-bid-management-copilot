from __future__ import annotations

import re
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from backend.app.core.config import Settings, get_settings
from backend.app.db.session import SessionLocal
from backend.app.models import Memory, Report, UploadedDocument, Workspace
from backend.app.models.enums import DocumentType, WorkspaceStatus

from .workspace_models import WorkspaceContext, WorkspaceMetadata, WorkspaceSummary

SessionFactory = Callable[[], Session]

WORKSPACE_FOLDERS = (
    "uploads",
    "parsed",
    "chunks",
    "embeddings",
    "reports",
    "memory",
    "logs",
)


class WorkspaceRepositoryError(RuntimeError):
    pass


class WorkspaceRepository:
    def __init__(
        self,
        settings: Settings | None = None,
        session_factory: SessionFactory | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._session_factory = session_factory or SessionLocal

    def create_workspace(self, name: str, description: str | None = None) -> WorkspaceMetadata:
        workspace_id = uuid.uuid4()
        folder_path = self.workspace_path(name)
        self.create_workspace_folders(folder_path)

        db = self._session_factory()
        try:
            workspace = Workspace(
                id=workspace_id,
                name=name,
                description=description,
                status=WorkspaceStatus.NEW,
            )
            db.add(workspace)
            db.commit()
            db.refresh(workspace)
            return self._to_metadata(workspace)
        except Exception:
            db.rollback()
            if folder_path.exists():
                shutil.rmtree(folder_path)
            raise
        finally:
            db.close()

    def get_by_id(self, workspace_id: str) -> Workspace | None:
        db = self._session_factory()
        try:
            return db.scalar(
                select(Workspace)
                .options(
                    selectinload(Workspace.uploaded_documents),
                    selectinload(Workspace.reports),
                    selectinload(Workspace.memory),
                )
                .where(Workspace.id == uuid.UUID(workspace_id))
            )
        finally:
            db.close()

    def get_by_name(self, name: str) -> Workspace | None:
        db = self._session_factory()
        try:
            return db.scalar(
                select(Workspace).where(func.lower(Workspace.name) == name.lower())
            )
        finally:
            db.close()

    def list_workspaces(self) -> list[WorkspaceSummary]:
        db = self._session_factory()
        try:
            workspaces = db.scalars(
                select(Workspace)
                .options(
                    selectinload(Workspace.uploaded_documents),
                    selectinload(Workspace.reports),
                )
                .order_by(Workspace.updated_at.desc())
            ).all()
            return [self._to_summary(workspace) for workspace in workspaces]
        finally:
            db.close()

    def save_workspace(self, workspace: Workspace) -> WorkspaceMetadata:
        db = self._session_factory()
        try:
            merged = db.merge(workspace)
            db.commit()
            db.refresh(merged)
            return self._to_metadata(merged)
        finally:
            db.close()

    def update_metadata(
        self,
        workspace_id: str,
        status: WorkspaceStatus | None = None,
        last_opened: datetime | None = None,
    ) -> WorkspaceMetadata:
        db = self._session_factory()
        try:
            workspace = self._load_or_raise(db, workspace_id)
            if status is not None:
                workspace.status = status
            if last_opened is not None:
                workspace.last_opened = last_opened
            workspace.updated_at = datetime.now(timezone.utc)
            db.commit()
            db.refresh(workspace)
            return self._to_metadata(workspace)
        finally:
            db.close()

    def set_active_workspace(self, workspace_id: str) -> WorkspaceMetadata:
        db = self._session_factory()
        try:
            target = self._load_or_raise(db, workspace_id)
            if target.status == WorkspaceStatus.ARCHIVED:
                raise WorkspaceRepositoryError("Archived workspace cannot be made active")

            active_workspaces = db.scalars(
                select(Workspace).where(Workspace.status == WorkspaceStatus.ACTIVE)
            ).all()
            for workspace in active_workspaces:
                if workspace.id != target.id:
                    workspace.status = WorkspaceStatus.NEW
                    workspace.updated_at = datetime.now(timezone.utc)

            now = datetime.now(timezone.utc)
            target.status = WorkspaceStatus.ACTIVE
            target.last_opened = now
            target.updated_at = now
            db.commit()
            db.refresh(target)
            return self._to_metadata(target)
        finally:
            db.close()

    def delete_workspace(self, workspace_id: str) -> None:
        db = self._session_factory()
        folder_path: Path | None = None
        try:
            workspace = self._load_or_raise(db, workspace_id)
            folder_path = self.workspace_path(workspace.name)
            db.delete(workspace)
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

        if folder_path and folder_path.exists():
            shutil.rmtree(folder_path)

    def load_workspace(self, workspace_id: str) -> WorkspaceMetadata:
        db = self._session_factory()
        try:
            workspace = self._load_or_raise(db, workspace_id)
            return self._to_metadata(workspace)
        finally:
            db.close()

    def read_metadata(self, workspace_id: str) -> WorkspaceMetadata:
        return self.load_workspace(workspace_id)

    def load_context(self, workspace_id: str) -> WorkspaceContext:
        db = self._session_factory()
        try:
            workspace = self._load_or_raise(db, workspace_id)
            folder_path = self.workspace_path(workspace.name)
            uploaded_documents = sorted(path.name for path in (folder_path / "uploads").glob("*"))
            parsed_documents = sorted(path.name for path in (folder_path / "parsed").glob("*"))
            generated_reports = sorted(path.name for path in (folder_path / "reports").glob("*"))

            active_rfp = next(
                (
                    document.filename
                    for document in workspace.uploaded_documents
                    if document.document_type == DocumentType.RFP
                ),
                None,
            )
            last_activity = self._last_activity(workspace)

            return WorkspaceContext(
                workspace_id=str(workspace.id),
                workspace_name=workspace.name,
                uploaded_documents=uploaded_documents,
                parsed_documents=parsed_documents,
                generated_reports=generated_reports,
                memory_summary=(
                    workspace.memory.conversation_summary if workspace.memory else None
                ),
                active_rfp=active_rfp,
                last_activity=last_activity,
            )
        finally:
            db.close()

    def validate_folder_structure(self, workspace_name: str) -> bool:
        root = self.workspace_path(workspace_name)
        return root.exists() and all((root / folder).is_dir() for folder in WORKSPACE_FOLDERS)

    def validate_metadata(self, metadata: WorkspaceMetadata) -> bool:
        return bool(metadata.workspace_id and metadata.name and metadata.status)

    def create_workspace_folders(self, folder_path: Path) -> None:
        for folder_name in WORKSPACE_FOLDERS:
            (folder_path / folder_name).mkdir(parents=True, exist_ok=True)

    def workspace_path(self, workspace_name: str) -> Path:
        return self._settings.workspace_root / self._safe_folder_name(workspace_name)

    @staticmethod
    def _safe_folder_name(workspace_name: str) -> str:
        safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", workspace_name.strip())
        return safe_name.strip("._") or "workspace"

    @staticmethod
    def _load_or_raise(db: Session, workspace_id: str) -> Workspace:
        workspace = db.scalar(
            select(Workspace)
            .options(
                selectinload(Workspace.uploaded_documents),
                selectinload(Workspace.reports),
                selectinload(Workspace.memory),
            )
            .where(Workspace.id == uuid.UUID(workspace_id))
        )
        if workspace is None:
            raise WorkspaceRepositoryError(f"Workspace not found: {workspace_id}")
        return workspace

    @staticmethod
    def _to_metadata(workspace: Workspace) -> WorkspaceMetadata:
        return WorkspaceMetadata(
            workspace_id=str(workspace.id),
            name=workspace.name,
            description=workspace.description,
            status=workspace.status,
            created_at=workspace.created_at,
            updated_at=workspace.updated_at,
            active_document_count=len(workspace.uploaded_documents),
            active_report_count=len(workspace.reports),
            last_opened=workspace.last_opened,
        )

    @staticmethod
    def _to_summary(workspace: Workspace) -> WorkspaceSummary:
        return WorkspaceSummary(
            workspace_id=str(workspace.id),
            name=workspace.name,
            description=workspace.description,
            status=workspace.status,
            active_document_count=len(workspace.uploaded_documents),
            active_report_count=len(workspace.reports),
            last_opened=workspace.last_opened,
        )

    @staticmethod
    def _last_activity(workspace: Workspace) -> datetime | None:
        candidates: list[datetime] = [
            workspace.updated_at,
            workspace.created_at,
        ]
        if workspace.last_opened is not None:
            candidates.append(workspace.last_opened)
        candidates.extend(document.uploaded_at for document in workspace.uploaded_documents)
        candidates.extend(report.generated_at for report in workspace.reports)
        if workspace.memory is not None:
            candidates.append(workspace.memory.updated_at)
        return max(candidates) if candidates else None
