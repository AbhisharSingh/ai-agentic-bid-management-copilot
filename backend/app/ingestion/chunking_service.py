from __future__ import annotations

import re
import uuid

from backend.app.core.config import Settings, get_settings
from backend.app.core.logging import get_logger

from .ingestion_models import DocumentChunk, DocumentMetadata, ParsedDocument

logger = get_logger(__name__)


class ChunkingService:
    def __init__(
        self,
        chunk_size_words: int | None = None,
        chunk_overlap_words: int | None = None,
        settings: Settings | None = None,
    ) -> None:
        app_settings = settings or get_settings()
        self._chunk_size_words = chunk_size_words or app_settings.ingestion_chunk_size_words
        self._chunk_overlap_words = (
            chunk_overlap_words
            if chunk_overlap_words is not None
            else app_settings.ingestion_chunk_overlap_words
        )
        if self._chunk_size_words <= 0:
            raise ValueError("Chunk size must be greater than zero")
        if self._chunk_overlap_words < 0:
            raise ValueError("Chunk overlap cannot be negative")
        if self._chunk_overlap_words >= self._chunk_size_words:
            raise ValueError("Chunk overlap must be smaller than chunk size")

    def chunk(
        self,
        parsed_document: ParsedDocument,
        metadata: DocumentMetadata,
    ) -> list[DocumentChunk]:
        logger.info("Chunking Started: %s", metadata.document_name)
        words = self._word_tokens(parsed_document.text)
        if not words:
            return []

        chunks: list[DocumentChunk] = []
        start = 0
        chunk_number = 1
        step = self._chunk_size_words - self._chunk_overlap_words

        while start < len(words):
            end = min(start + self._chunk_size_words, len(words))
            chunk_words = words[start:end]
            chunk_text = " ".join(chunk_words)
            chunk_id = self._build_chunk_id(
                metadata.workspace_id,
                metadata.document_name,
                chunk_number,
            )
            chunks.append(
                DocumentChunk(
                    chunk_id=chunk_id,
                    chunk_number=chunk_number,
                    document_name=metadata.document_name,
                    workspace_id=metadata.workspace_id,
                    document_type=metadata.document_type,
                    text=chunk_text,
                    metadata={
                        "workspace_id": metadata.workspace_id,
                        "document_type": metadata.document_type.value,
                        "document_name": metadata.document_name,
                        "chunk_number": chunk_number,
                        "source": metadata.source,
                        "title": metadata.title or "",
                    },
                )
            )
            if end == len(words):
                break
            start += step
            chunk_number += 1

        logger.info("Chunking Completed: %s chunks", len(chunks))
        return chunks

    @staticmethod
    def _word_tokens(text: str) -> list[str]:
        return re.findall(r"\S+", text)

    @staticmethod
    def _build_chunk_id(workspace_id: str, document_name: str, chunk_number: int) -> str:
        raw = f"{workspace_id}:{document_name}:{chunk_number}"
        return str(uuid.uuid5(uuid.NAMESPACE_URL, raw))
