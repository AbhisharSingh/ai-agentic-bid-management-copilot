from __future__ import annotations

import re

from backend.app.core.logging import get_logger

from .exceptions import RFPAnalysisError
from .models import RFPAnalysis, RFPAnalysisInput

logger = get_logger(__name__)


class RFPAnalysisService:
    def analyze(self, payload: RFPAnalysisInput) -> RFPAnalysis:
        if not payload.text.strip():
            raise RFPAnalysisError("Parsed RFP text is required for analysis")

        sections = self._sections(payload.text)
        full_text = payload.text
        analysis = RFPAnalysis(
            client=self._extract_client(full_text, payload.document_name),
            industry=self._extract_industry(full_text),
            project_name=self._extract_project_name(full_text, payload.document_name),
            business_goals=self._items_for(sections, ("business goals", "objectives", "goals")),
            scope=self._items_for(sections, ("scope", "scope of work")),
            deliverables=self._items_for(sections, ("deliverables", "submission deliverables")),
            timeline=self._line_after_label(full_text, ("timeline", "project timeline")),
            submission_deadline=self._line_after_label(full_text, ("submission deadline", "deadline", "due date")),
            eligibility_criteria=self._items_for(sections, ("eligibility", "eligibility criteria")),
            evaluation_criteria=self._items_for(sections, ("evaluation", "evaluation criteria")),
            mandatory_certifications=self._extract_certifications(full_text),
            mandatory_documents=self._items_for(sections, ("mandatory documents", "documents required")),
            commercial_terms=self._items_for(sections, ("commercial terms", "commercial")),
            penalty_clauses=self._items_for(sections, ("penalty", "penalty clauses", "liquidated damages")),
            payment_terms=self._items_for(sections, ("payment", "payment terms")),
            support_requirements=self._items_for(sections, ("support", "support requirements", "sla")),
            assumptions=self._items_for(sections, ("assumptions",)),
            dependencies=self._items_for(sections, ("dependencies", "client dependencies")),
            source_document=payload.document_name,
            confidence=self._confidence(full_text),
        )
        logger.info("RFP analysis completed for %s", payload.document_name)
        return analysis

    @staticmethod
    def _sections(text: str) -> dict[str, str]:
        sections: dict[str, list[str]] = {}
        current = "document"
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith("#"):
                current = stripped.lstrip("#").strip().lower() or "section"
                sections.setdefault(current, [])
            else:
                sections.setdefault(current, []).append(line)
        return {heading: "\n".join(lines).strip() for heading, lines in sections.items()}

    @classmethod
    def _items_for(cls, sections: dict[str, str], aliases: tuple[str, ...]) -> list[str]:
        for heading, content in sections.items():
            if any(alias in heading for alias in aliases):
                return cls._split_items(content)
        return []

    @staticmethod
    def _split_items(text: str) -> list[str]:
        items: list[str] = []
        for line in text.splitlines():
            item = re.sub(r"^\s*[-*•]?\s*(?:\d+\.)?\s*", "", line).strip()
            if item:
                items.append(item)
        if not items and text.strip():
            items = [sentence.strip() for sentence in re.split(r"(?<=[.;])\s+", text) if sentence.strip()]
        return items[:20]

    @staticmethod
    def _extract_client(text: str, document_name: str) -> str:
        match = re.search(r"(?:client|buyer|customer)\s*[:\-]\s*(.+)", text, re.IGNORECASE)
        if match:
            return match.group(1).strip()[:120]
        return document_name.replace("_", " ").replace("-", " ").rsplit(".", 1)[0].title()

    @staticmethod
    def _extract_project_name(text: str, document_name: str) -> str:
        match = re.search(r"(?:project|rfp title|title)\s*[:\-]\s*(.+)", text, re.IGNORECASE)
        if match:
            return match.group(1).strip()[:160]
        for line in text.splitlines():
            stripped = line.strip(" #")
            if stripped:
                return stripped[:160]
        return document_name

    @staticmethod
    def _extract_industry(text: str) -> str | None:
        industries = ("banking", "insurance", "retail", "healthcare", "public sector", "manufacturing")
        lower_text = text.lower()
        for industry in industries:
            if industry in lower_text:
                return industry.title()
        return None

    @staticmethod
    def _line_after_label(text: str, labels: tuple[str, ...]) -> str | None:
        for label in labels:
            match = re.search(rf"{re.escape(label)}\s*[:\-]\s*(.+)", text, re.IGNORECASE)
            if match:
                return match.group(1).strip()[:160]
        return None

    @staticmethod
    def _extract_certifications(text: str) -> list[str]:
        patterns = (
            r"ISO\s?\d{4,5}(?:-\d+)?",
            r"CMMI\s*(?:Level\s*)?\d",
            r"SOC\s*2(?:\s*Type\s*II)?",
        )
        found: set[str] = set()
        for pattern in patterns:
            found.update(match.group(0).upper().replace("  ", " ") for match in re.finditer(pattern, text, re.IGNORECASE))
        return sorted(found)

    @staticmethod
    def _confidence(text: str) -> float:
        signals = sum(1 for word in ("scope", "deliverable", "deadline", "eligibility", "evaluation") if word in text.lower())
        return min(0.95, 0.55 + signals * 0.08)
