from __future__ import annotations

from backend.app.core.logging import get_logger

from .ingestion_models import DocumentType

logger = get_logger(__name__)


class DocumentClassifier:
    def classify(self, filename: str, content: str = "") -> DocumentType:
        text = f"{filename} {content[:5000]}".lower()
        text = text.replace("_", " ").replace("-", " ")

        keyword_map: list[tuple[DocumentType, tuple[str, ...]]] = [
            (
                DocumentType.PRICING_GUIDELINE,
                ("pricing guideline", "role rates", "margin guidelines", "cost calculation"),
            ),
            (
                DocumentType.CERTIFICATION,
                ("certificate", "certification", "iso 27001", "iso9001", "cmmi", "soc 2"),
            ),
            (
                DocumentType.CASE_STUDY,
                ("case study", "business problem", "business benefits", "technologies used"),
            ),
            (
                DocumentType.RFP,
                ("request for proposal", "rfp", "submission deadline", "evaluation criteria"),
            ),
            (
                DocumentType.CLARIFICATION,
                ("clarification", "question:", "answer:", "clarification response"),
            ),
            (
                DocumentType.CONTRACT,
                ("contract", "termination", "liability", "confidentiality", "payment terms"),
            ),
            (
                DocumentType.PROPOSAL,
                ("proposal", "executive summary", "solution approach", "commercial proposal"),
            ),
            (
                DocumentType.COMPANY_PROFILE,
                ("company profile", "company overview", "core competencies", "employee strength"),
            ),
            (
                DocumentType.METHODOLOGY,
                ("methodology", "delivery approach", "phase 1", "governance", "quality controls"),
            ),
        ]

        for document_type, keywords in keyword_map:
            if any(keyword in text for keyword in keywords):
                logger.debug("Classified %s as %s", filename, document_type.value)
                return document_type

        logger.debug("Classified %s as OTHER", filename)
        return DocumentType.OTHER
