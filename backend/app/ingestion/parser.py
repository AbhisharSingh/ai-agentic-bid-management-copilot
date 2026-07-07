from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.app.core.config import Settings, get_settings
from backend.app.core.logging import get_logger

from .ingestion_models import ParsedDocument

logger = get_logger(__name__)


class DocumentParser:
    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()

    def parse(self, file_path: Path) -> ParsedDocument:
        suffix = file_path.suffix.lower()
        logger.info("Parsing Started: %s", file_path)

        try:
            if suffix in {".md", ".txt"}:
                return self._parse_text_file(file_path)
            if suffix in {".pdf", ".docx"}:
                return self._parse_with_docling(file_path)
            return ParsedDocument(
                document_name=file_path.name,
                success=False,
                error_message=f"Unsupported file type: {suffix}",
            )
        except Exception as exc:
            logger.exception("Parser Failure: %s", file_path)
            return ParsedDocument(
                document_name=file_path.name,
                success=False,
                error_message=f"Parser failure for {file_path.name}: {exc}",
            )

    def _parse_text_file(self, file_path: Path) -> ParsedDocument:
        text = file_path.read_text(encoding="utf-8")
        title = self._extract_title(text) or file_path.stem
        return ParsedDocument(
            document_name=file_path.name,
            text=text,
            structured_json={
                "document_name": file_path.name,
                "title": title,
                "sections": self._extract_markdown_sections(text),
            },
            page_count=1,
            title=title,
            parser_name="text",
            success=True,
        )

    def _parse_with_docling(self, file_path: Path) -> ParsedDocument:
        try:
            from docling.document_converter import DocumentConverter
        except ImportError:
            return ParsedDocument(
                document_name=file_path.name,
                success=False,
                parser_name=self._settings.parser_engine,
                error_message=(
                    "Docling is not installed. Install docling to parse PDF and DOCX files."
                ),
            )

        try:
            converter = DocumentConverter()
            result = converter.convert(str(file_path))
            document = result.document
            text = document.export_to_markdown()
            title = self._extract_title(text) or file_path.stem
            structured_json = self._docling_to_json(document)
            return ParsedDocument(
                document_name=file_path.name,
                text=text,
                structured_json=structured_json,
                page_count=self._extract_page_count(structured_json),
                title=title,
                parser_name="docling",
                success=True,
            )
        except Exception as exc:
            logger.exception("Docling parser failed for %s", file_path)
            return ParsedDocument(
                document_name=file_path.name,
                success=False,
                parser_name="docling",
                error_message=f"Docling parser failed: {exc}",
            )

    @staticmethod
    def _extract_title(text: str) -> str | None:
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith("#"):
                return stripped.lstrip("#").strip()
            if stripped:
                return stripped[:120]
        return None

    @staticmethod
    def _extract_markdown_sections(text: str) -> list[dict[str, Any]]:
        sections: list[dict[str, Any]] = []
        current_heading = "Document"
        current_lines: list[str] = []

        for line in text.splitlines():
            if line.startswith("#"):
                if current_lines:
                    sections.append(
                        {"heading": current_heading, "text": "\n".join(current_lines).strip()}
                    )
                    current_lines = []
                current_heading = line.lstrip("#").strip() or "Section"
            else:
                current_lines.append(line)

        if current_lines:
            sections.append(
                {"heading": current_heading, "text": "\n".join(current_lines).strip()}
            )
        return sections

    @staticmethod
    def _docling_to_json(document: Any) -> dict[str, Any]:
        if hasattr(document, "export_to_dict"):
            exported = document.export_to_dict()
            if isinstance(exported, dict):
                return exported
        if hasattr(document, "model_dump"):
            exported = document.model_dump()
            if isinstance(exported, dict):
                return exported
        return {"text": document.export_to_markdown()}

    @staticmethod
    def _extract_page_count(structured_json: dict[str, Any]) -> int | None:
        pages = structured_json.get("pages")
        if isinstance(pages, list):
            return len(pages)
        return None
