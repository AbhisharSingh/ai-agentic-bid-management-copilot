from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from backend.app.models.enums import WorkspaceStatus


class WorkspaceMetadata(BaseModel):
    workspace_id: str
    name: str
    description: Optional[str] = None
    status: WorkspaceStatus
    created_at: datetime
    updated_at: datetime
    active_document_count: int = 0
    active_report_count: int = 0
    last_opened: Optional[datetime] = None


class WorkspaceSummary(BaseModel):
    workspace_id: str
    name: str
    description: Optional[str] = None
    status: WorkspaceStatus
    active_document_count: int = 0
    active_report_count: int = 0
    last_opened: Optional[datetime] = None


class WorkspaceContext(BaseModel):
    workspace_id: str
    workspace_name: str
    uploaded_documents: list[str] = Field(default_factory=list)
    parsed_documents: list[str] = Field(default_factory=list)
    generated_reports: list[str] = Field(default_factory=list)
    memory_summary: Optional[str] = None
    active_rfp: Optional[str] = None
    last_activity: Optional[datetime] = None
