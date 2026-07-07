from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import datetime, timezone
from typing import Any, Union

from chromadb.api.models.Collection import Collection

from backend.app.core.logging import get_logger

from .collection_manager import (
    WORKSPACE_DOCUMENTS_COLLECTION,
    CollectionManager,
)
from .embedding_service import generate_embedding

logger = get_logger(__name__)

MetadataValue = Union[str, int, float, bool]
Metadata = dict[str, MetadataValue]
WhereFilter = dict[str, Any]
EmbeddingFunction = Callable[[str], list[float]]


class VectorRepositoryError(RuntimeError):
    pass


class VectorRepository:
    def __init__(
        self,
        collection_manager: CollectionManager | None = None,
        embedding_function: EmbeddingFunction = generate_embedding,
    ) -> None:
        self._collection_manager = collection_manager or CollectionManager()
        self._embedding_function = embedding_function

    def add_document(
        self,
        collection_name: str,
        document_id: str,
        text: str,
        metadata: Metadata | None = None,
    ) -> None:
        try:
            collection = self._collection_manager.create(collection_name)
            document_metadata = self._with_created_at(metadata)
            embedding = self._embedding_function(text)
            logger.info("Adding document %s to collection %s", document_id, collection_name)
            collection.add(
                ids=[document_id],
                documents=[text],
                embeddings=[embedding],
                metadatas=[document_metadata],
            )
        except Exception as exc:
            logger.exception("Failed to add document %s", document_id)
            raise VectorRepositoryError(f"Could not add document '{document_id}'") from exc

    def delete_document(self, collection_name: str, document_id: str) -> None:
        try:
            collection = self._collection_manager.get(collection_name)
            logger.info("Deleting document %s from collection %s", document_id, collection_name)
            collection.delete(ids=[document_id])
        except Exception as exc:
            logger.exception("Failed to delete document %s", document_id)
            raise VectorRepositoryError(f"Could not delete document '{document_id}'") from exc

    def update_document(
        self,
        collection_name: str,
        document_id: str,
        text: str,
        metadata: Metadata | None = None,
    ) -> None:
        try:
            collection = self._collection_manager.get(collection_name)
            document_metadata = self._with_created_at(metadata)
            embedding = self._embedding_function(text)
            logger.info("Updating document %s in collection %s", document_id, collection_name)
            collection.update(
                ids=[document_id],
                documents=[text],
                embeddings=[embedding],
                metadatas=[document_metadata],
            )
        except Exception as exc:
            logger.exception("Failed to update document %s", document_id)
            raise VectorRepositoryError(f"Could not update document '{document_id}'") from exc

    def search(
        self,
        collection_name: str,
        query_text: str,
        limit: int = 6,
        where: WhereFilter | None = None,
    ) -> dict[str, Any]:
        try:
            collection = self._collection_manager.get(collection_name)
            query_embedding = self._embedding_function(query_text)
            logger.debug("Searching collection %s with limit %s", collection_name, limit)
            return collection.query(
                query_embeddings=[query_embedding],
                n_results=limit,
                where=where,
                include=["documents", "metadatas", "distances"],
            )
        except Exception as exc:
            logger.exception("Failed to search collection %s", collection_name)
            raise VectorRepositoryError(
                f"Could not search collection '{collection_name}'"
            ) from exc

    def search_by_metadata(
        self,
        collection_name: str,
        where: WhereFilter,
        limit: int = 100,
    ) -> dict[str, Any]:
        try:
            collection = self._collection_manager.get(collection_name)
            logger.debug("Getting documents from %s with metadata filter", collection_name)
            return collection.get(
                where=where,
                limit=limit,
                include=["documents", "metadatas"],
            )
        except Exception as exc:
            logger.exception("Failed metadata search in collection %s", collection_name)
            raise VectorRepositoryError(
                f"Could not search metadata in collection '{collection_name}'"
            ) from exc

    def delete_workspace(
        self,
        workspace_id: str,
        collection_name: str = WORKSPACE_DOCUMENTS_COLLECTION,
    ) -> None:
        try:
            collection = self._collection_manager.get(collection_name)
            logger.info(
                "Deleting workspace vectors for workspace %s from collection %s",
                workspace_id,
                collection_name,
            )
            collection.delete(where={"workspace_id": workspace_id})
        except Exception as exc:
            logger.exception("Failed to delete vectors for workspace %s", workspace_id)
            raise VectorRepositoryError(
                f"Could not delete vectors for workspace '{workspace_id}'"
            ) from exc

    @staticmethod
    def _with_created_at(metadata: Metadata | None) -> Metadata:
        document_metadata: Metadata = dict(metadata or {})
        document_metadata.setdefault(
            "created_at",
            datetime.now(timezone.utc).isoformat(),
        )
        return document_metadata
