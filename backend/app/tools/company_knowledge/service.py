from __future__ import annotations

from typing import Any, Protocol

from backend.app.core.config import Settings, get_settings
from backend.app.core.logging import get_logger
from backend.app.vector.collection_manager import (
    COMPANY_KNOWLEDGE_COLLECTION,
    WORKSPACE_DOCUMENTS_COLLECTION,
)
from backend.app.vector.vector_repository import VectorRepository

from .exceptions import CompanyKnowledgeError
from .models import KnowledgeSearchRequest, KnowledgeSearchResult, RetrievedChunk

logger = get_logger(__name__)


class VectorSearchRepository(Protocol):
    def search(
        self,
        collection_name: str,
        query_text: str,
        limit: int = 6,
        where: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        ...


class CompanyKnowledgeService:
    CATEGORY_TO_DOCUMENT_TYPE = {
        "case_studies": "CASE_STUDY",
        "winning_proposals": "PROPOSAL",
        "historical_rfps": "RFP",
        "methodologies": "METHODOLOGY",
        "company_profile": "COMPANY_PROFILE",
        "contracts": "CONTRACT",
        "pricing_guidelines": "PRICING_GUIDELINE",
        "clarifications": "CLARIFICATION",
        "templates": "PROPOSAL",
    }

    def __init__(
        self,
        repository: VectorSearchRepository | None = None,
        settings: Settings | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._repository = repository or VectorRepository()

    def search(self, request: KnowledgeSearchRequest) -> KnowledgeSearchResult:
        if not request.query.strip():
            raise CompanyKnowledgeError("Knowledge search query is required")

        chunks: list[RetrievedChunk] = []
        company_filter = self._company_filter(request.categories)
        chunks.extend(
            self._search_collection(
                collection_name=self._settings.company_knowledge_collection or COMPANY_KNOWLEDGE_COLLECTION,
                query=request.query,
                limit=request.limit,
                where=company_filter,
            )
        )
        if request.workspace_id:
            chunks.extend(
                self._search_collection(
                    collection_name=self._settings.workspace_documents_collection or WORKSPACE_DOCUMENTS_COLLECTION,
                    query=request.query,
                    limit=request.limit,
                    where={"workspace_id": request.workspace_id},
                )
            )

        ranked = sorted(chunks, key=lambda chunk: chunk.similarity_score, reverse=True)[: request.limit]
        sources = [
            {
                "source_doc": source_doc,
                "citations": sorted(
                    chunk.citation for chunk in ranked if chunk.source_doc == source_doc
                ),
            }
            for source_doc in sorted({chunk.source_doc for chunk in ranked})
        ]
        logger.info("Knowledge search returned %s chunks", len(ranked))
        return KnowledgeSearchResult(query=request.query, retrieved_chunks=ranked, sources=sources)

    def _search_collection(
        self,
        collection_name: str,
        query: str,
        limit: int,
        where: dict[str, Any] | None = None,
    ) -> list[RetrievedChunk]:
        try:
            payload = self._repository.search(collection_name, query, limit=limit, where=where)
        except Exception as exc:
            logger.exception("Knowledge retrieval failed from %s", collection_name)
            raise CompanyKnowledgeError(f"Knowledge retrieval failed from {collection_name}") from exc
        return self._normalize(collection_name, payload)

    @classmethod
    def _company_filter(cls, categories: list[str]) -> dict[str, Any] | None:
        document_types = [
            cls.CATEGORY_TO_DOCUMENT_TYPE[category]
            for category in categories
            if category in cls.CATEGORY_TO_DOCUMENT_TYPE
        ]
        if not document_types:
            return None
        if len(document_types) == 1:
            return {"document_type": document_types[0]}
        return {"document_type": {"$in": document_types}}

    @staticmethod
    def _normalize(collection_name: str, payload: dict[str, Any]) -> list[RetrievedChunk]:
        documents = payload.get("documents") or [[]]
        metadatas = payload.get("metadatas") or [[]]
        distances = payload.get("distances") or [[]]
        normalized: list[RetrievedChunk] = []
        for document, metadata, distance in zip(documents[0], metadatas[0], distances[0]):
            meta = dict(metadata or {})
            source_doc = str(meta.get("document_name") or meta.get("source") or "unknown")
            score = max(0.0, min(1.0, 1.0 - float(distance or 0.0)))
            chunk_number = meta.get("chunk_number", "n/a")
            normalized.append(
                RetrievedChunk(
                    text=str(document),
                    source_doc=source_doc,
                    collection=collection_name,
                    metadata=meta,
                    similarity_score=score,
                    citation=f"{source_doc}#chunk-{chunk_number}",
                )
            )
        return normalized
