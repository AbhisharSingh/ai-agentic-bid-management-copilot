import tempfile
import unittest
import uuid
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from backend.app.core.config import Settings
from backend.app.db.base import Base
import backend.app.models  # noqa: F401
from backend.app.models import Memory, Report, UploadedDocument, Workspace
from backend.app.models.enums import (
    ApprovalStatus,
    DocumentType,
    ReportType,
    WorkspaceStatus,
)
from backend.app.workspace.workspace_manager import WorkspaceManager
from backend.app.workspace.workspace_repository import WorkspaceRepository
from backend.app.workspace.workspace_service import WorkspaceService, WorkspaceServiceError


class WorkspaceManagementTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.engine = create_engine(f"sqlite:///{self.root / 'workspace.db'}", future=True)
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(
            bind=self.engine,
            autoflush=False,
            autocommit=False,
            expire_on_commit=False,
        )
        self.settings = Settings(
            workspace_root=self.root / "workspace",
            sqlite_db_path=self.root / "workspace.db",
            chroma_path=self.root / "chroma",
        )
        repository = WorkspaceRepository(
            settings=self.settings,
            session_factory=self.SessionLocal,
        )
        self.manager = WorkspaceManager(
            service=WorkspaceService(repository),
            settings=self.settings,
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_workspace_creation_creates_metadata_and_folders(self) -> None:
        metadata = self.manager.create_workspace("ABC Bank Bid", "Cloud RFP")

        self.assertEqual(metadata.name, "ABC Bank Bid")
        self.assertEqual(metadata.status, WorkspaceStatus.NEW)
        workspace_path = self.settings.workspace_root / "ABC_Bank_Bid"
        for folder in (
            "uploads",
            "parsed",
            "chunks",
            "embeddings",
            "reports",
            "memory",
            "logs",
        ):
            self.assertTrue((workspace_path / folder).is_dir())

        with self.SessionLocal() as session:
            workspace = session.scalar(select(Workspace))
            self.assertIsNotNone(workspace)
            self.assertEqual(workspace.name, "ABC Bank Bid")

    def test_duplicate_workspace_names_are_prevented(self) -> None:
        self.manager.create_workspace("ABC Bank Bid")

        with self.assertRaises(WorkspaceServiceError):
            self.manager.create_workspace("abc bank bid")

    def test_database_enforces_unique_workspace_names(self) -> None:
        with self.SessionLocal() as session:
            session.add(Workspace(id=uuid.uuid4(), name="ABC Bank Bid"))
            session.add(Workspace(id=uuid.uuid4(), name="ABC Bank Bid"))

            with self.assertRaises(IntegrityError):
                session.commit()

    def test_workspace_context_loads_documents_reports_and_memory(self) -> None:
        metadata = self.manager.create_workspace("ABC Bank Bid")
        workspace_path = self.settings.workspace_root / "ABC_Bank_Bid"
        (workspace_path / "uploads" / "rfp.md").write_text("RFP", encoding="utf-8")
        (workspace_path / "parsed" / "rfp.json").write_text("{}", encoding="utf-8")
        (workspace_path / "reports" / "summary.md").write_text("report", encoding="utf-8")

        with self.SessionLocal() as session:
            session.add(
                UploadedDocument(
                    id=uuid.uuid4(),
                    workspace_id=uuid.UUID(metadata.workspace_id),
                    filename="rfp.md",
                    document_type=DocumentType.RFP,
                    original_path=str(workspace_path / "uploads" / "rfp.md"),
                    parsed_path=str(workspace_path / "parsed" / "rfp.json"),
                )
            )
            session.add(
                Report(
                    id=uuid.uuid4(),
                    workspace_id=uuid.UUID(metadata.workspace_id),
                    report_type=ReportType.EXECUTIVE_SUMMARY,
                    version=1,
                    file_path=str(workspace_path / "reports" / "summary.md"),
                    approval_status=ApprovalStatus.DRAFT,
                )
            )
            session.add(
                Memory(
                    id=uuid.uuid4(),
                    workspace_id=uuid.UUID(metadata.workspace_id),
                    conversation_summary="Discussed cloud migration scope.",
                    workspace_facts={},
                    planner_state={},
                )
            )
            session.commit()

        context = self.manager.get_workspace_context(metadata.workspace_id)

        self.assertEqual(context.workspace_name, "ABC Bank Bid")
        self.assertEqual(context.uploaded_documents, ["rfp.md"])
        self.assertEqual(context.parsed_documents, ["rfp.json"])
        self.assertEqual(context.generated_reports, ["summary.md"])
        self.assertEqual(context.memory_summary, "Discussed cloud migration scope.")
        self.assertEqual(context.active_rfp, "rfp.md")
        self.assertIsNotNone(context.last_activity)

    def test_workspace_switching_keeps_one_active_workspace(self) -> None:
        first = self.manager.create_workspace("First Bid")
        second = self.manager.create_workspace("Second Bid")

        self.manager.switch_workspace(first.workspace_id)
        second_active = self.manager.switch_workspace(second.workspace_id)

        self.assertEqual(second_active.status, WorkspaceStatus.ACTIVE)
        with self.SessionLocal() as session:
            workspaces = session.scalars(select(Workspace)).all()
            active = [workspace for workspace in workspaces if workspace.status == WorkspaceStatus.ACTIVE]
            self.assertEqual(len(active), 1)
            self.assertEqual(str(active[0].id), second.workspace_id)

    def test_archive_workspace(self) -> None:
        metadata = self.manager.create_workspace("Archive Me")

        archived = self.manager.archive_workspace(metadata.workspace_id)

        self.assertEqual(archived.status, WorkspaceStatus.ARCHIVED)

    def test_delete_workspace_removes_metadata_and_folder(self) -> None:
        metadata = self.manager.create_workspace("Delete Me")
        workspace_path = self.settings.workspace_root / "Delete_Me"

        self.manager.delete_workspace(metadata.workspace_id)

        self.assertFalse(workspace_path.exists())
        with self.SessionLocal() as session:
            workspace = session.scalar(select(Workspace))
            self.assertIsNone(workspace)


if __name__ == "__main__":
    unittest.main()
