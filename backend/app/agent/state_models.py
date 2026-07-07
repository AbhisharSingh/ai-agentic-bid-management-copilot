from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field

from backend.app.workspace.workspace_models import WorkspaceContext


class StateBaseModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class WorkspaceState(StateBaseModel):
    workspace_context: Optional[WorkspaceContext] = None


class ConversationState(StateBaseModel):
    user_query: Optional[str] = None
    conversation_history: list[dict[str, Any]] = Field(default_factory=list)
    conversation_summary: Optional[str] = None


class PlanningState(StateBaseModel):
    intent: Optional[str] = None
    current_step: Optional[str] = None
    completed_steps: list[str] = Field(default_factory=list)
    pending_steps: list[str] = Field(default_factory=list)
    execution_plan: dict[str, Any] = Field(default_factory=dict)


class DocumentState(StateBaseModel):
    active_rfp: Optional[str] = None
    uploaded_documents: list[str] = Field(default_factory=list)
    parsed_documents: list[str] = Field(default_factory=list)


class RetrievalState(StateBaseModel):
    retrieved_chunks: list[dict[str, Any]] = Field(default_factory=list)
    retrieval_sources: list[dict[str, Any]] = Field(default_factory=list)


class ToolExecutionState(StateBaseModel):
    selected_tool: Optional[str] = None
    tool_input: dict[str, Any] = Field(default_factory=dict)
    tool_output: dict[str, Any] = Field(default_factory=dict)
    tool_history: list[dict[str, Any]] = Field(default_factory=list)


class BusinessAnalysisState(StateBaseModel):
    rfp_summary: Optional[dict[str, Any]] = None
    compliance_matrix: Optional[dict[str, Any]] = None
    gap_analysis: Optional[dict[str, Any]] = None
    risk_report: Optional[dict[str, Any]] = None
    opportunity_score: Optional[dict[str, Any]] = None
    pricing_estimate: Optional[dict[str, Any]] = None
    proposal_draft: Optional[dict[str, Any]] = None
    clarification_questions: Optional[dict[str, Any]] = None
    report_bundle: Optional[dict[str, Any]] = None
    explainability: Optional[dict[str, Any]] = None


class MemoryState(StateBaseModel):
    workspace_memory: dict[str, Any] = Field(default_factory=dict)
    conversation_memory: dict[str, Any] = Field(default_factory=dict)


class OutputState(StateBaseModel):
    final_response: Optional[str] = None
    report_path: Optional[str] = None
    confidence_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class ExecutionState(StateBaseModel):
    status: str = "initialized"
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    environment_status: dict[str, Any] = Field(default_factory=dict)
    iteration_count: int = 0
    max_iterations: int = 8
