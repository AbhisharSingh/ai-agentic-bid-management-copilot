from dataclasses import dataclass
from functools import lru_cache
from os import getenv
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    project_name: str = "AI Bid Management Copilot"
    environment: str = "local"
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"
    sqlite_db_path: Path = Path("data/sqlite/bid_copilot.db")
    chroma_path: Path = Path("data/chroma")
    company_knowledge_collection: str = "company_knowledge"
    workspace_documents_collection: str = "workspace_documents"
    workspace_root: Path = Path("workspace")
    ollama_host: str = "http://localhost:11434"
    planner_model: str = "qwen2.5:14b-instruct"
    embedding_model: str = "nomic-embed-text"
    max_upload_size_bytes: int = 25 * 1024 * 1024
    supported_document_extensions: tuple[str, ...] = (
        ".pdf",
        ".docx",
        ".md",
        ".txt",
    )
    ingestion_chunk_size_words: int = 500
    ingestion_chunk_overlap_words: int = 50
    parser_engine: str = "docling"


@lru_cache
def get_settings() -> Settings:
    return Settings(
        project_name=getenv("PROJECT_NAME", Settings.project_name),
        environment=getenv("ENVIRONMENT", Settings.environment),
        api_v1_prefix=getenv("API_V1_PREFIX", Settings.api_v1_prefix),
        log_level=getenv("LOG_LEVEL", Settings.log_level),
        sqlite_db_path=Path(getenv("SQLITE_DB_PATH", str(Settings.sqlite_db_path))),
        chroma_path=Path(getenv("CHROMA_PATH", str(Settings.chroma_path))),
        company_knowledge_collection=getenv(
            "COMPANY_KNOWLEDGE_COLLECTION",
            Settings.company_knowledge_collection,
        ),
        workspace_documents_collection=getenv(
            "WORKSPACE_DOCUMENTS_COLLECTION",
            Settings.workspace_documents_collection,
        ),
        workspace_root=Path(getenv("WORKSPACE_ROOT", str(Settings.workspace_root))),
        ollama_host=getenv("OLLAMA_HOST", Settings.ollama_host),
        planner_model=getenv("PLANNER_MODEL", Settings.planner_model),
        embedding_model=getenv("EMBEDDING_MODEL", Settings.embedding_model),
        max_upload_size_bytes=int(
            getenv("MAX_UPLOAD_SIZE_BYTES", str(Settings.max_upload_size_bytes))
        ),
        supported_document_extensions=tuple(
            extension.strip().lower()
            for extension in getenv(
                "SUPPORTED_DOCUMENT_EXTENSIONS",
                ",".join(Settings.supported_document_extensions),
            ).split(",")
            if extension.strip()
        ),
        ingestion_chunk_size_words=int(
            getenv(
                "INGESTION_CHUNK_SIZE_WORDS",
                str(Settings.ingestion_chunk_size_words),
            )
        ),
        ingestion_chunk_overlap_words=int(
            getenv(
                "INGESTION_CHUNK_OVERLAP_WORDS",
                str(Settings.ingestion_chunk_overlap_words),
            )
        ),
        parser_engine=getenv("PARSER_ENGINE", Settings.parser_engine),
    )
