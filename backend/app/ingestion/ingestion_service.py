from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path
from typing import Callable

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.core.config import Settings, get_settings
from backend.app.core.logging import get_logger
from backend.app.db.session import SessionLocal
from backend.app.models import UploadedDocument
from backend.app.models.enums import DocumentType as DbDocumentType
from backend.app.vector.collection_manager import WORKSPACE_DOCUMENTS_COLLECTION
from backend.app.vector.vector_repository import VectorRepository, VectorRepositoryError

from .chunking_service import ChunkingService
from .document_classifier import DocumentClassifier
from .ingestion_models import (
    DocumentChunk,
    DocumentMetadata,
    DocumentType,
    IngestionResult,
    ParsedDocument,
)
from .metadata_extractor import MetadataExtractor
from .parser import DocumentParser

logger = get_logger(__name__)

SessionFactory = Callable[[], Session]


class IngestionService:
    def __init__(
        self,
        settings: Settings | None = None,
        classifier: DocumentClassifier | None = None,
        parser: DocumentParser | None = None,
        metadata_extractor: MetadataExtractor | None = None,
        chunking_service: ChunkingService | None = None,
        vector_repository: VectorRepository | None = None,
        session_factory: SessionFactory | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._classifier = classifier or DocumentClassifier()
        self._parser = parser or DocumentParser(self._settings)
        self._metadata_extractor = metadata_extractor or MetadataExtractor()
        self._chunking_service = chunking_service or ChunkingService(settings=self._settings)
        self._vector_repository = vector_repository or VectorRepository()
        self._session_factory = session_factory or SessionLocal

    def ingest(self, file_path: Path, workspace_id: str, source: str = "upload") -> IngestionResult:
        logger.info("Upload Started: %s", file_path)
        document_name = file_path.name

        try:
            self._validate_file(file_path)
        except ValueError as exc:
            return self._failure(workspace_id, document_name, "validation", str(exc))

        workspace_root = self._workspace_root(workspace_id)
        self._ensure_workspace_folders(workspace_root)

        try:
            upload_path = self._copy_to_uploads(file_path, workspace_root)
        except OSError as exc:
            logger.exception("Upload copy failed")
            return self._failure(workspace_id, document_name, "upload", str(exc))

        initial_content = self._read_text_preview(upload_path)
        document_type = self._classifier.classify(upload_path.name, initial_content)
        logger.info("Document Type Determined: %s", document_type.value)

        parsed_document = self._parser.parse(upload_path)
        if not parsed_document.success:
            return self._failure(
                workspace_id,
                document_name,
                "parse",
                parsed_document.error_message or "Parser failure",
                document_type,
                original_path=str(upload_path),
            )

        document_type = self._classifier.classify(upload_path.name, parsed_document.text)
        logger.info("Document Type Confirmed: %s", document_type.value)

        metadata = self._metadata_extractor.extract(
            workspace_id=workspace_id,
            document_name=upload_path.name,
            document_type=document_type,
            parsed_document=parsed_document,
            source=source,
        )

        parsed_path = workspace_root / "parsed" / f"{upload_path.stem}.json"
        chunks_path = workspace_root / "chunks" / f"{upload_path.stem}_chunks.json"

        try:
            self._save_parsed_json(parsed_path, parsed_document, metadata)
        except OSError as exc:
            logger.exception("Parsed JSON save failed")
            return self._failure(workspace_id, document_name, "parse_save", str(exc), document_type)

        chunks = self._chunking_service.chunk(parsed_document, metadata)
        try:
            self._save_chunks_json(chunks_path, chunks)
        except OSError as exc:
            logger.exception("Chunk JSON save failed")
            return self._failure(workspace_id, document_name, "chunk_save", str(exc), document_type)

        try:
            self._store_embeddings(chunks)
        except VectorRepositoryError as exc:
            return self._failure(workspace_id, document_name, "embedding", str(exc), document_type)

        try:
            document_id = self._store_metadata(
                workspace_id=workspace_id,
                document_name=upload_path.name,
                document_type=document_type,
                original_path=upload_path,
                parsed_path=parsed_path,
            )
        except SQLAlchemyError as exc:
            logger.exception("Database Failure")
            return self._failure(workspace_id, document_name, "database", str(exc), document_type)

        logger.info("Pipeline Completed: %s", document_name)
        return IngestionResult(
            success=True,
            workspace_id=workspace_id,
            document_name=upload_path.name,
            document_type=document_type,
            document_id=document_id,
            original_path=str(upload_path),
            parsed_path=str(parsed_path),
            chunks_path=str(chunks_path),
            chunk_count=len(chunks),
            message="Document ingestion completed successfully",
        )

    def _validate_file(self, file_path: Path) -> None:
        if not file_path.exists() or not file_path.is_file():
            raise ValueError(f"File does not exist: {file_path}")

        extension = file_path.suffix.lower()
        if extension not in self._settings.supported_document_extensions:
            raise ValueError(f"Invalid file type: {extension}")

        file_size = file_path.stat().st_size
        if file_size > self._settings.max_upload_size_bytes:
            raise ValueError(
                f"Large file: {file_size} bytes exceeds "
                f"{self._settings.max_upload_size_bytes} bytes"
            )

    def _workspace_root(self, workspace_id: str) -> Path:
        return self._settings.workspace_root / workspace_id

    @staticmethod
    def _ensure_workspace_folders(workspace_root: Path) -> None:
        for folder_name in (
            "uploads",
            "parsed",
            "chunks",
            "embeddings",
            "reports",
            "memory",
            "logs",
        ):
            (workspace_root / folder_name).mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _copy_to_uploads(file_path: Path, workspace_root: Path) -> Path:
        safe_name = Path(file_path.name).name
        destination = workspace_root / "uploads" / safe_name
        if file_path.resolve() != destination.resolve():
            shutil.copy2(file_path, destination)
        return destination

    @staticmethod
    def _read_text_preview(file_path: Path) -> str:
        if file_path.suffix.lower() not in {".md", ".txt"}:
            return ""
        try:
            return file_path.read_text(encoding="utf-8")[:5000]
        except UnicodeDecodeError:
            return ""

    @staticmethod
    def _save_parsed_json(
        parsed_path: Path,
        parsed_document: ParsedDocument,
        metadata: DocumentMetadata,
    ) -> None:
        logger.info("Saving parsed JSON: %s", parsed_path)
        payload = {
            "metadata": metadata.model_dump(mode="json"),
            "parsed_document": parsed_document.model_dump(mode="json"),
        }
        parsed_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    @staticmethod
    def _save_chunks_json(chunks_path: Path, chunks: list[DocumentChunk]) -> None:
        logger.info("Saving chunks JSON: %s", chunks_path)
        payload = [chunk.model_dump(mode="json") for chunk in chunks]
        chunks_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _store_embeddings(self, chunks: list[DocumentChunk]) -> None:
        for chunk in chunks:
            logger.info("Embedding Generated: %s", chunk.chunk_id)
            self._vector_repository.add_document(
                collection_name=WORKSPACE_DOCUMENTS_COLLECTION,
                document_id=chunk.chunk_id,
                text=chunk.text,
                metadata={
                    "workspace_id": chunk.workspace_id,
                    "document_type": chunk.document_type.value,
                    "document_name": chunk.document_name,
                    "chunk_number": chunk.chunk_number,
                    "source": str(chunk.metadata.get("source", "upload")),
                    "title": str(chunk.metadata.get("title", "")),
                },
            )
            logger.info("Stored in ChromaDB: %s", chunk.chunk_id)

    def _store_metadata(
        self,
        workspace_id: str,
        document_name: str,
        document_type: DocumentType,
        original_path: Path,
        parsed_path: Path,
    ) -> str:
        db = self._session_factory()
        try:
            document = UploadedDocument(
                id=uuid.uuid4(),
                workspace_id=uuid.UUID(workspace_id),
                filename=document_name,
                document_type=self._to_db_document_type(document_type),
                original_path=str(original_path),
                parsed_path=str(parsed_path),
            )
            db.add(document)
            db.commit()
            logger.info("Metadata Saved: %s", document.id)
            return str(document.id)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    @staticmethod
    def _to_db_document_type(document_type: DocumentType) -> DbDocumentType:
        try:
            return DbDocumentType(document_type.value)
        except ValueError:
            return DbDocumentType.OTHER

    @staticmethod
    def _failure(
        workspace_id: str,
        document_name: str,
        stage: str,
        message: str,
        document_type: DocumentType | None = None,
        original_path: str | None = None,
    ) -> IngestionResult:
        logger.error("%s failed for %s: %s", stage, document_name, message)
        return IngestionResult(
            success=False,
            workspace_id=workspace_id,
            document_name=document_name,
            document_type=document_type,
            original_path=original_path,
            error_stage=stage,
            message=message,
            errors=[message],
        )
