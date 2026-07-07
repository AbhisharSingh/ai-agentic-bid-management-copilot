from __future__ import annotations

from datetime import datetime, timezone

from backend.app.core.logging import get_logger

from .ingestion_models import DocumentMetadata, DocumentType, ParsedDocument

logger = get_logger(__name__)


class MetadataExtractor:
    def extract(
        self,
        workspace_id: str,
        document_name: str,
        document_type: DocumentType,
        parsed_document: ParsedDocument,
        source: str = "upload",
    ) -> DocumentMetadata:
        metadata = DocumentMetadata(
            workspace_id=workspace_id,
            document_name=document_name,
            document_type=document_type,
            upload_time=datetime.now(timezone.utc),
            page_count=parsed_document.page_count,
            language=parsed_document.language or self._detect_language(parsed_document.text),
            title=parsed_document.title,
            created_by=parsed_document.created_by,
            source=source,
            tags=self._build_tags(document_type, parsed_document.text),
        )
        logger.info("Metadata Extracted: %s", document_name)
        return metadata

    @staticmethod
    def _detect_language(text: str) -> str:
        if not text.strip():
            return "unknown"
        return "en"

    @staticmethod
    def _build_tags(document_type: DocumentType, text: str) -> list[str]:
        tags = {document_type.value.lower()}
        lower_text = text.lower()
        for keyword in (
            "cloud",
            "ai",
            "data",
            "devops",
            "banking",
            "insurance",
            "retail",
            "healthcare",
            "security",
            "pricing",
        ):
            if keyword in lower_text:
                tags.add(keyword)
        return sorted(tags)
