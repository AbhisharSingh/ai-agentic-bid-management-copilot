from __future__ import annotations

from functools import lru_cache

import chromadb
from chromadb.api import ClientAPI

from backend.app.core.config import Settings, get_settings
from backend.app.core.logging import get_logger

logger = get_logger(__name__)


class ChromaClientError(RuntimeError):
    pass


@lru_cache
def get_chroma_client() -> ClientAPI:
    settings = get_settings()
    return create_chroma_client(settings)


def create_chroma_client(settings: Settings) -> ClientAPI:
    try:
        settings.chroma_path.mkdir(parents=True, exist_ok=True)
        logger.info("Initializing ChromaDB PersistentClient at %s", settings.chroma_path)
        return chromadb.PersistentClient(path=str(settings.chroma_path))
    except Exception as exc:
        logger.exception("Failed to initialize ChromaDB client")
        raise ChromaClientError("Could not initialize ChromaDB client") from exc
