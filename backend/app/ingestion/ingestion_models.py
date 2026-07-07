from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class DocumentType(str, Enum):
    RFP = "RFP"
    CLARIFICATION = "CLARIFICATION"
    CONTRACT = "CONTRACT"
    PROPOSAL = "PROPOSAL"
    COMPANY_PROFILE = "COMPANY_PROFILE"
    METHODOLOGY = "METHODOLOGY"
    PRICING_GUIDELINE = "PRICING_GUIDELINE"
    CERTIFICATION = "CERTIFICATION"
    CASE_STUDY = "CASE_STUDY"
    OTHER = "OTHER"


class DocumentMetadata(BaseModel):
    workspace_id: str
    document_name: str
    document_type: DocumentType
    upload_time: datetime
    page_count: Optional[int] = None
    language: str = "unknown"
    title: Optional[str] = None
    created_by: Optional[str] = None
    source: str = "upload"
    tags: list[str] = Field(default_factory=list)


class ParsedDocument(BaseModel):
    document_name: str
    text: str = ""
    structured_json: dict[str, Any] = Field(default_factory=dict)
    page_count: Optional[int] = None
    title: Optional[str] = None
    created_by: Optional[str] = None
    language: str = "unknown"
    parser_name: str = "unknown"
    success: bool = True
    error_message: Optional[str] = None


class DocumentChunk(BaseModel):
    chunk_id: str
    chunk_number: int
    document_name: str
    workspace_id: str
    document_type: DocumentType
    text: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class IngestionResult(BaseModel):
    success: bool
    workspace_id: str
    document_name: str
    document_type: Optional[DocumentType] = None
    document_id: Optional[str] = None
    original_path: Optional[str] = None
    parsed_path: Optional[str] = None
    chunks_path: Optional[str] = None
    chunk_count: int = 0
    error_stage: Optional[str] = None
    message: str
    errors: list[str] = Field(default_factory=list)
