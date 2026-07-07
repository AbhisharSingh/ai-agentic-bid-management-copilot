from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from .state_models import (
    BusinessAnalysisState,
    ConversationState,
    DocumentState,
    ExecutionState,
    MemoryState,
    OutputState,
    PlanningState,
    RetrievalState,
    ToolExecutionState,
    WorkspaceState,
)


class BidCopilotState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    user_id: Optional[str] = None
    workspace_id: str

    workspace: WorkspaceState = Field(default_factory=WorkspaceState)
    conversation: ConversationState = Field(default_factory=ConversationState)
    planning: PlanningState = Field(default_factory=PlanningState)
    documents: DocumentState = Field(default_factory=DocumentState)
    retrieval: RetrievalState = Field(default_factory=RetrievalState)
    tool_execution: ToolExecutionState = Field(default_factory=ToolExecutionState)
    business_analysis: BusinessAnalysisState = Field(default_factory=BusinessAnalysisState)
    memory: MemoryState = Field(default_factory=MemoryState)
    output: OutputState = Field(default_factory=OutputState)
    execution: ExecutionState = Field(default_factory=ExecutionState)
