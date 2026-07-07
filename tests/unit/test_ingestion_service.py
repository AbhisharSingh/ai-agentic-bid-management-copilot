import tempfile
import unittest
import uuid
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from backend.app.core.config import Settings
from backend.app.db.base import Base
import backend.app.models  # noqa: F401
from backend.app.ingestion.ingestion_service import IngestionService
from backend.app.models import UploadedDocument, Workspace
from backend.app.vector.vector_repository import VectorRepositoryError


class FakeVectorRepository:
    def __init__(self, should_fail: bool = False) -> None:
        self.should_fail = should_fail
        self.added_documents = []

    def add_document(self, collection_name, document_id, text, metadata=None):
        if self.should_fail:
            raise VectorRepositoryError("fake embedding failure")
        self.added_documents.append(
            {
                "collection_name": collection_name,
                "document_id": document_id,
                "text": text,
                "metadata": metadata or {},
            }
        )


class IngestionServiceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.engine = create_engine(f"sqlite:///{self.root / 'test.db'}", future=True)
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(
            bind=self.engine,
            autoflush=False,
            autocommit=False,
            expire_on_commit=False,
        )
        self.workspace_id = str(uuid.uuid4())
        with self.SessionLocal() as session:
            session.add(Workspace(id=uuid.UUID(self.workspace_id), name="ABC Bank Bid"))
            session.commit()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _settings(self) -> Settings:
        return Settings(
            workspace_root=self.root / "workspace",
            sqlite_db_path=self.root / "test.db",
            chroma_path=self.root / "chroma",
            max_upload_size_bytes=1024 * 1024,
            ingestion_chunk_size_words=20,
            ingestion_chunk_overlap_words=5,
        )

    def test_pipeline_success(self) -> None:
        source_file = self.root / "sample_rfp.md"
        source_file.write_text(
            "# Request for Proposal\n\n"
            "Submission deadline and evaluation criteria for a cloud migration RFP. "
            "The scope includes deliverables, eligibility, timeline, and penalties.",
            encoding="utf-8",
        )
        vector_repo = FakeVectorRepository()
        service = IngestionService(
            settings=self._settings(),
            vector_repository=vector_repo,
            session_factory=self.SessionLocal,
        )

        result = service.ingest(source_file, self.workspace_id)

        self.assertTrue(result.success)
        self.assertGreater(result.chunk_count, 0)
        self.assertTrue(Path(result.original_path).exists())
        self.assertTrue(Path(result.parsed_path).exists())
        self.assertTrue(Path(result.chunks_path).exists())
        self.assertEqual(len(vector_repo.added_documents), result.chunk_count)

        with self.SessionLocal() as session:
            documents = session.scalars(select(UploadedDocument)).all()
            self.assertEqual(len(documents), 1)
            self.assertEqual(documents[0].filename, "sample_rfp.md")

    def test_pipeline_failure_for_invalid_file_type(self) -> None:
        source_file = self.root / "malware.exe"
        source_file.write_text("not allowed", encoding="utf-8")
        service = IngestionService(
            settings=self._settings(),
            vector_repository=FakeVectorRepository(),
            session_factory=self.SessionLocal,
        )

        result = service.ingest(source_file, self.workspace_id)

        self.assertFalse(result.success)
        self.assertEqual(result.error_stage, "validation")
        self.assertIn("Invalid file type", result.message)

    def test_pipeline_failure_for_embedding_error(self) -> None:
        source_file = self.root / "sample_rfp.md"
        source_file.write_text(
            "# RFP\n\nSubmission deadline and evaluation criteria.",
            encoding="utf-8",
        )
        service = IngestionService(
            settings=self._settings(),
            vector_repository=FakeVectorRepository(should_fail=True),
            session_factory=self.SessionLocal,
        )

        result = service.ingest(source_file, self.workspace_id)

        self.assertFalse(result.success)
        self.assertEqual(result.error_stage, "embedding")


if __name__ == "__main__":
    unittest.main()
