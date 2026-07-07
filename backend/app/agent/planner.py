from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field

from backend.app.core.logging import get_logger

from .environment import EnvironmentStatus
from .state import BidCopilotState
from .tool_registry import ToolRegistry

logger = get_logger(__name__)


class ExecutionPlan(BaseModel):
    intent: str
    requires_retrieval: bool = False
    requires_tool: bool = False
    tool_sequence: list[str] = Field(default_factory=list)
    can_respond_immediately: bool = False
    response: Optional[str] = None
    reason: str = ""


class PlannerError(RuntimeError):
    pass


TOOL_PLANS: dict[str, list[str]] = {
    "rfp": ["rfp_tool"],
    "knowledge": ["knowledge_tool"],
    "compliance": ["rfp_tool", "knowledge_tool", "compliance_tool"],
    "gap": ["rfp_tool", "knowledge_tool", "compliance_tool", "gap_tool"],
    "risk": ["rfp_tool", "knowledge_tool", "compliance_tool", "gap_tool", "risk_tool"],
    "opportunity": [
        "rfp_tool",
        "knowledge_tool",
        "compliance_tool",
        "gap_tool",
        "risk_tool",
        "opportunity_tool",
    ],
    "pricing": [
        "rfp_tool",
        "knowledge_tool",
        "compliance_tool",
        "gap_tool",
        "risk_tool",
        "opportunity_tool",
        "pricing_tool",
    ],
    "proposal": [
        "rfp_tool",
        "knowledge_tool",
        "compliance_tool",
        "gap_tool",
        "risk_tool",
        "opportunity_tool",
        "pricing_tool",
        "proposal_tool",
    ],
    "clarification": [
        "rfp_tool",
        "knowledge_tool",
        "compliance_tool",
        "gap_tool",
        "risk_tool",
        "clarification_tool",
    ],
    "report": [
        "rfp_tool",
        "knowledge_tool",
        "compliance_tool",
        "gap_tool",
        "risk_tool",
        "opportunity_tool",
        "report_tool",
    ],
    "explainability": ["explainability_tool"],
    "memory": ["memory_tool"],
}


class PlannerNode:
    def __init__(self, tool_registry: ToolRegistry) -> None:
        self._tool_registry = tool_registry

    def run(self, state: BidCopilotState) -> BidCopilotState:
        logger.info("Node Execution: planner")
        try:
            plan = self.create_plan(state)
            logger.info("Planner Decisions: %s", plan.model_dump(mode="json"))
            patch = self._plan_to_patch(state, plan)
            return BidCopilotState.model_validate(
                self._deep_merge(state.model_dump(mode="python"), patch)
            )
        except Exception as exc:
            logger.exception("Planner Failure")
            errors = list(state.execution.errors)
            errors.append(f"Planner failure: {exc}")
            return BidCopilotState.model_validate(
                self._deep_merge(
                    state.model_dump(mode="python"),
                    {
                        "execution": {"status": "planner_failed", "errors": errors},
                        "output": {
                            "final_response": (
                                "I could not create an execution plan for this request."
                            )
                        },
                    },
                )
            )

    def create_plan(self, state: BidCopilotState) -> ExecutionPlan:
        environment_status = EnvironmentStatus.model_validate(
            state.execution.environment_status or {}
        )
        query = (state.conversation.user_query or "").strip()
        query_lower = query.lower()

        if state.execution.status == "tool_execution_complete" and state.tool_execution.tool_output:
            return ExecutionPlan(
                intent=state.planning.intent or "tool_complete",
                can_respond_immediately=True,
                response="The requested orchestration step completed successfully.",
                reason="Tool execution completed.",
            )

        if not query:
            return ExecutionPlan(
                intent="unknown",
                can_respond_immediately=True,
                response="Please enter a question or request for the bid workspace.",
                reason="No user query was provided.",
            )

        if self._is_general_question(query_lower):
            return ExecutionPlan(
                intent="general_question",
                can_respond_immediately=True,
                response=(
                    "I can answer general bid-management questions without running "
                    "workspace tools."
                ),
                reason="General informational query. Workspace validation is not required.",
            )

        if not environment_status.workspace_available:
            return ExecutionPlan(
                intent="workspace_missing",
                can_respond_immediately=True,
                response="Please create or open a valid workspace before continuing.",
                reason="Workspace validation failed.",
            )

        intent = self._detect_intent(query_lower)
        if intent in {
            "rfp",
            "compliance",
            "gap",
            "risk",
            "opportunity",
            "pricing",
            "proposal",
            "clarification",
            "report",
            "explainability",
        } and not environment_status.rfp_available:
            return ExecutionPlan(
                intent="rfp_missing",
                can_respond_immediately=True,
                response="Please upload an RFP before running document analysis workflows.",
                reason="The requested workflow requires an active RFP.",
            )

        if not intent:
            return ExecutionPlan(
                intent="unknown",
                can_respond_immediately=True,
                response=(
                    "I am not sure which bid workflow to run yet. Please ask for an RFP "
                    "summary, knowledge lookup, compliance check, risk review, pricing, "
                    "proposal, clarification questions, report, explainability, or memory update."
                ),
                reason="No matching orchestration intent.",
            )

        tool_sequence = TOOL_PLANS[intent]
        if any(not self._tool_registry.has_tool(tool_name) for tool_name in tool_sequence):
            raise PlannerError("Plan selected a tool that is not registered")

        return ExecutionPlan(
            intent=intent,
            requires_retrieval="knowledge_tool" in tool_sequence,
            requires_tool=True,
            tool_sequence=tool_sequence,
            can_respond_immediately=False,
            reason="Ordered execution plan created with prerequisite tools.",
        )

    @staticmethod
    def _detect_intent(query_lower: str) -> Optional[str]:
        if any(term in query_lower for term in ("knowledge", "similar", "case study", "retrieve")):
            return "knowledge"

        if any(term in query_lower for term in ("rfp", "summarize", "summary", "extract")):
            return "rfp"

        if "compliance" in query_lower:
            return "compliance"

        if "gap" in query_lower:
            return "gap"

        if "risk" in query_lower:
            return "risk"

        if any(term in query_lower for term in ("opportunity", "go/no-go", "go no go")):
            return "opportunity"

        if "pricing" in query_lower or "price" in query_lower:
            return "pricing"

        if "proposal" in query_lower or "draft" in query_lower:
            return "proposal"

        if "clarification" in query_lower or "question" in query_lower:
            return "clarification"

        if "report" in query_lower:
            return "report"

        if "explainability" in query_lower or "explain" in query_lower:
            return "explainability"

        if "memory" in query_lower or "remember" in query_lower:
            return "memory"

        return None

    @staticmethod
    def _is_general_question(query_lower: str) -> bool:
        return any(
            phrase in query_lower
            for phrase in (
                "what is an rfp",
                "what is a compliance matrix",
                "what is compliance matrix",
                "explain procurement lifecycle",
                "explain bid",
                "what is bid management",
                "define rfp",
            )
        )

    @staticmethod
    def _plan_to_patch(state: BidCopilotState, plan: ExecutionPlan) -> dict[str, Any]:
        pending_steps = list(plan.tool_sequence)
        selected_tool = pending_steps[0] if pending_steps else None
        status = "ready_for_tool" if selected_tool else "ready_for_response"
        final_response = plan.response if plan.can_respond_immediately else state.output.final_response
        tool_input = dict(state.tool_execution.tool_input)
        tool_input.setdefault("workspace_id", state.workspace_id)
        tool_input.setdefault("query", state.conversation.user_query or "")
        tool_input.setdefault("active_rfp", state.documents.active_rfp)
        return {
            "planning": {
                "intent": plan.intent,
                "current_step": selected_tool,
                "pending_steps": pending_steps,
                "execution_plan": plan.model_dump(mode="json"),
            },
            "tool_execution": {
                "selected_tool": selected_tool,
                "tool_input": tool_input,
            },
            "output": {"final_response": final_response},
            "execution": {"status": status},
        }

    @classmethod
    def _deep_merge(cls, base: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
        merged = dict(base)
        for key, value in patch.items():
            if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
                merged[key] = cls._deep_merge(merged[key], value)
            else:
                merged[key] = value
        return merged
