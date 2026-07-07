from __future__ import annotations

from pathlib import Path

from backend.app.core.config import Settings, get_settings
from backend.app.core.logging import get_logger
from backend.app.ingestion.chunking_service import ChunkingService
from backend.app.ingestion.ingestion_models import DocumentType
from backend.app.ingestion.metadata_extractor import MetadataExtractor
from backend.app.ingestion.parser import DocumentParser
from backend.app.vector.chroma_client import create_chroma_client
from backend.app.vector.collection_manager import CollectionManager
from backend.app.vector.vector_repository import VectorRepository

logger = get_logger(__name__)

COMPANY_KNOWLEDGE_WORKSPACE_ID = "company_knowledge"

FOLDER_DOCUMENT_TYPES = {
    "case_studies": DocumentType.CASE_STUDY,
    "certifications": DocumentType.CERTIFICATION,
    "company_profile": DocumentType.COMPANY_PROFILE,
    "contracts": DocumentType.CONTRACT,
    "delivery_methodologies": DocumentType.METHODOLOGY,
    "historical_rfps": DocumentType.RFP,
    "pricing_guidelines": DocumentType.PRICING_GUIDELINE,
    "proposal_templates": DocumentType.PROPOSAL,
    "technical_methodologies": DocumentType.METHODOLOGY,
}


class CompanyKnowledgeSeedError(RuntimeError):
    pass


def seed_company_knowledge(settings: Settings | None = None) -> int:
    app_settings = settings or get_settings()
    knowledge_root = Path("data/company_knowledge")
    if not knowledge_root.exists():
        raise CompanyKnowledgeSeedError(f"Company knowledge folder not found: {knowledge_root}")

    documents = sorted(
        path
        for path in knowledge_root.rglob("*.md")
        if path.name.lower() != "readme.md"
    )
    if not documents:
        raise CompanyKnowledgeSeedError("No company knowledge Markdown documents found")

    client = create_chroma_client(app_settings)
    collection_manager = CollectionManager(client=client)
    collection = collection_manager.reset(app_settings.company_knowledge_collection)
    vector_repository = VectorRepository(collection_manager=collection_manager)
    parser = DocumentParser(app_settings)
    metadata_extractor = MetadataExtractor()
    chunking_service = ChunkingService(settings=app_settings)

    chunk_count = 0
    for document_path in documents:
        parsed_document = parser.parse(document_path)
        if not parsed_document.success:
            raise CompanyKnowledgeSeedError(
                f"Could not parse {document_path}: {parsed_document.error_message}"
            )

        document_type = _document_type_for(document_path)
        metadata = metadata_extractor.extract(
            workspace_id=COMPANY_KNOWLEDGE_WORKSPACE_ID,
            document_name=str(document_path.relative_to(knowledge_root)),
            document_type=document_type,
            parsed_document=parsed_document,
            source="company_knowledge",
        )
        chunks = chunking_service.chunk(parsed_document, metadata)
        for chunk in chunks:
            vector_repository.add_document(
                collection_name=app_settings.company_knowledge_collection,
                document_id=chunk.chunk_id,
                text=chunk.text,
                metadata={
                    "workspace_id": COMPANY_KNOWLEDGE_WORKSPACE_ID,
                    "document_type": chunk.document_type.value,
                    "document_name": chunk.document_name,
                    "chunk_number": chunk.chunk_number,
                    "source": "company_knowledge",
                    "title": str(chunk.metadata.get("title", "")),
                },
            )
            chunk_count += 1

    stored_count = collection.count()
    if stored_count != chunk_count:
        raise CompanyKnowledgeSeedError(
            f"Seed verification failed: expected {chunk_count}, found {stored_count}"
        )

    logger.info("Company knowledge seeded into ChromaDB: %s chunks", stored_count)
    return stored_count


def _document_type_for(document_path: Path) -> DocumentType:
    for parent in document_path.parents:
        if parent.name in FOLDER_DOCUMENT_TYPES:
            return FOLDER_DOCUMENT_TYPES[parent.name]
    return DocumentType.OTHER


if __name__ == "__main__":
    count = seed_company_knowledge()
    print(f"Seeded company knowledge chunks: {count}")
