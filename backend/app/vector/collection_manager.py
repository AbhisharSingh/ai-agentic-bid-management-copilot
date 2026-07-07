from __future__ import annotations

from collections.abc import Iterable

from chromadb.api import ClientAPI
from chromadb.api.models.Collection import Collection

from backend.app.core.config import Settings, get_settings
from backend.app.core.logging import get_logger

from .chroma_client import get_chroma_client

logger = get_logger(__name__)

_settings = get_settings()
COMPANY_KNOWLEDGE_COLLECTION = _settings.company_knowledge_collection
WORKSPACE_DOCUMENTS_COLLECTION = _settings.workspace_documents_collection


def get_default_collection_names(settings: Settings | None = None) -> tuple[str, str]:
    app_settings = settings or get_settings()
    return (
        app_settings.company_knowledge_collection,
        app_settings.workspace_documents_collection,
    )


class CollectionManagerError(RuntimeError):
    pass


class CollectionManager:
    def __init__(
        self,
        client: ClientAPI | None = None,
        collection_names: Iterable[str] | None = None,
    ) -> None:
        self._client = client or get_chroma_client()
        self._collection_names = tuple(collection_names or get_default_collection_names())

    def initialize_default_collections(self) -> None:
        for collection_name in self._collection_names:
            self.create(collection_name)

    def create(self, collection_name: str) -> Collection:
        try:
            logger.info("Creating or getting ChromaDB collection: %s", collection_name)
            return self._client.get_or_create_collection(name=collection_name)
        except Exception as exc:
            logger.exception("Failed to create ChromaDB collection: %s", collection_name)
            raise CollectionManagerError(
                f"Could not create collection '{collection_name}'"
            ) from exc

    def get(self, collection_name: str) -> Collection:
        try:
            logger.debug("Getting ChromaDB collection: %s", collection_name)
            return self._client.get_collection(name=collection_name)
        except Exception as exc:
            logger.exception("Failed to get ChromaDB collection: %s", collection_name)
            raise CollectionManagerError(
                f"Could not get collection '{collection_name}'"
            ) from exc

    def delete(self, collection_name: str) -> None:
        try:
            logger.info("Deleting ChromaDB collection: %s", collection_name)
            self._client.delete_collection(name=collection_name)
        except Exception as exc:
            logger.exception("Failed to delete ChromaDB collection: %s", collection_name)
            raise CollectionManagerError(
                f"Could not delete collection '{collection_name}'"
            ) from exc

    def reset(self, collection_name: str) -> Collection:
        try:
            logger.info("Resetting ChromaDB collection: %s", collection_name)
            self.delete(collection_name)
        except CollectionManagerError:
            logger.info("Collection did not exist before reset: %s", collection_name)
        return self.create(collection_name)
