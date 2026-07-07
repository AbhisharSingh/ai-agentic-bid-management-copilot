from __future__ import annotations

from typing import Any

import requests

from backend.app.core.config import Settings, get_settings
from backend.app.core.logging import get_logger

logger = get_logger(__name__)


class EmbeddingServiceError(RuntimeError):
    pass


def generate_embedding(text: str) -> list[float]:
    settings = get_settings()
    return _generate_embedding(text=text, settings=settings)


def _generate_embedding(text: str, settings: Settings) -> list[float]:
    if not text.strip():
        raise EmbeddingServiceError("Cannot generate an embedding for empty text")

    endpoint = f"{settings.ollama_host.rstrip('/')}/api/embeddings"
    payload: dict[str, Any] = {
        "model": settings.embedding_model,
        "prompt": text,
    }

    try:
        logger.debug("Generating embedding with Ollama model: %s", settings.embedding_model)
        response = requests.post(endpoint, json=payload, timeout=60)
        response.raise_for_status()
        data = response.json()
        embedding = data.get("embedding")
    except requests.RequestException as exc:
        logger.exception("Ollama embedding request failed")
        raise EmbeddingServiceError("Ollama embedding request failed") from exc
    except ValueError as exc:
        logger.exception("Ollama embedding response was not valid JSON")
        raise EmbeddingServiceError("Ollama embedding response was not valid JSON") from exc

    if not isinstance(embedding, list) or not all(
        isinstance(value, (int, float)) for value in embedding
    ):
        logger.error("Ollama embedding response did not include a numeric embedding")
        raise EmbeddingServiceError("Ollama embedding response was missing embedding data")

    return [float(value) for value in embedding]
