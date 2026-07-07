from __future__ import annotations

from typing import Any, Optional

from backend.app.core.logging import get_logger

from .state import BidCopilotState
from .tool_registry import ToolRegistry, ToolRegistryError

logger = get_logger(__name__)


class ToolExecutionError(RuntimeError):
    pass


TOOL_PREREQUISITES: dict[str, list[str]] = {
    "compliance_tool": ["rfp_summary"],
    "gap_tool": ["compliance_matrix"],
    "risk_tool": ["compliance_matrix"],
    "opportunity_tool": ["compliance_matrix", "risk_report"],
    "pricing_tool": ["opportunity_score"],
    "proposal_tool": ["pricing_estimate"],
    "clarification_tool": ["rfp_summary", "compliance_matrix", "gap_analysis", "risk_report"],
    "report_tool": ["rfp_summary"],
}


BUSINESS_OUTPUT_FIELDS = {
    "rfp_summary",
    "compliance_matrix",
    "gap_analysis",
    "risk_report",
    "opportunity_score",
    "pricing_estimate",
    "proposal_draft",
    "clarification_questions",
    "report_bundle",
    "explainability",
}

RETRIEVAL_OUTPUT_FIELDS = {
    "retrieved_chunks",
    "retrieval_sources",
}


class ToolExecutorNode:
    def __init__(self, tool_registry: ToolRegistry, max_retries: int = 1) -> None:
        self._tool_registry = tool_registry
        self._max_retries = max_retries

    def run(self, state: BidCopilotState) -> BidCopilotState:
        logger.info("Node Execution: tool_executor")
        selected_tool = state.tool_execution.selected_tool
        if not selected_tool:
            return self._with_error(state, "No selected tool to execute")

        try:
            registered_tool = self._tool_registry.get(selected_tool)
        except ToolRegistryError as exc:
            return self._with_error(state, str(exc))

        prerequisite_error = self._validate_prerequisites(selected_tool, state)
        if prerequisite_error:
            return self._with_error(state, prerequisite_error)

        tool_input = self._build_tool_input(state)
        validation_error = self._validate_inputs(
            registered_tool.spec.required_inputs,
            tool_input,
        )
        if validation_error:
            return self._with_error(state, validation_error)

        last_error: Optional[Exception] = None
        for attempt in range(self._max_retries + 1):
            try:
                logger.info(
                    "Tool Invocations: tool=%s attempt=%s",
                    selected_tool,
                    attempt + 1,
                )
                output = registered_tool.function(state, tool_input)
                return self._with_success(state, selected_tool, tool_input, output)
            except Exception as exc:
                last_error = exc
                logger.exception("Tool Failure: %s attempt=%s", selected_tool, attempt + 1)
                if attempt < self._max_retries:
                    logger.info("Retries: tool=%s next_attempt=%s", selected_tool, attempt + 2)

        return self._with_error(
            state,
            f"Tool failed after retries: {selected_tool}: {last_error}",
        )

    @staticmethod
    def _validate_inputs(
        required_inputs: list[str],
        tool_input: dict[str, Any],
    ) -> Optional[str]:
        missing = [
            required_input
            for required_input in required_inputs
            if tool_input.get(required_input) in (None, "")
        ]
        if missing:
            return f"Validation failure for tool input. Missing: {', '.join(missing)}"
        return None

    @staticmethod
    def _validate_prerequisites(tool_name: str, state: BidCopilotState) -> Optional[str]:
        missing = [
            field
            for field in TOOL_PREREQUISITES.get(tool_name, [])
            if getattr(state.business_analysis, field, None) in (None, {})
        ]
        if missing:
            return (
                f"Validation failure for tool prerequisites. {tool_name} requires: "
                f"{', '.join(missing)}"
            )

        if tool_name == "pricing_tool":
            recommendation = (state.business_analysis.opportunity_score or {}).get(
                "recommendation"
            )
            if recommendation != "GO":
                return "Pricing is blocked until Opportunity Score returns GO"

        return None

    @staticmethod
    def _build_tool_input(state: BidCopilotState) -> dict[str, Any]:
        tool_input = dict(state.tool_execution.tool_input)
        tool_input.setdefault("workspace_id", state.workspace_id)
        tool_input.setdefault("query", state.conversation.user_query or "")
        tool_input.setdefault("active_rfp", state.documents.active_rfp)

        for field in BUSINESS_OUTPUT_FIELDS:
            value = getattr(state.business_analysis, field, None)
            if value not in (None, {}):
                tool_input.setdefault(field, value)
        for field in RETRIEVAL_OUTPUT_FIELDS:
            value = getattr(state.retrieval, field, None)
            if value:
                tool_input.setdefault(field, value)
        return tool_input

    def _with_success(
        self,
        state: BidCopilotState,
        tool_name: str,
        tool_input: dict[str, Any],
        tool_output: dict[str, Any],
    ) -> BidCopilotState:
        pending_steps = list(state.planning.pending_steps)
        if pending_steps and pending_steps[0] == tool_name:
            pending_steps = pending_steps[1:]
        elif tool_name in pending_steps:
            pending_steps.remove(tool_name)

        completed_steps = list(state.planning.completed_steps)
        completed_steps.append(tool_name)
        tool_history = list(state.tool_execution.tool_history)
        tool_history.append(
            {
                "tool": tool_name,
                "input": tool_input,
                "output": tool_output,
                "status": "success",
            }
        )

        next_tool = pending_steps[0] if pending_steps else None
        status = "ready_for_tool" if next_tool else "tool_execution_complete"
        business_patch = self._business_output_patch(tool_name, tool_output)
        retrieval_patch = self._retrieval_output_patch(tool_output)
        patch = {
            "planning": {
                "current_step": next_tool,
                "completed_steps": completed_steps,
                "pending_steps": pending_steps,
            },
            "tool_execution": {
                "selected_tool": next_tool,
                "tool_output": tool_output,
                "tool_history": tool_history,
            },
            "execution": {
                "status": status,
                "iteration_count": state.execution.iteration_count + 1,
            },
        }
        if business_patch:
            patch["business_analysis"] = business_patch
        if retrieval_patch:
            patch["retrieval"] = retrieval_patch
        logger.info("State Updates: tool=%s status=success", tool_name)
        return BidCopilotState.model_validate(
            self._deep_merge(state.model_dump(mode="python"), patch)
        )

    def _with_error(self, state: BidCopilotState, message: str) -> BidCopilotState:
        errors = list(state.execution.errors)
        errors.append(message)
        tool_history = list(state.tool_execution.tool_history)
        if state.tool_execution.selected_tool:
            tool_history.append(
                {
                    "tool": state.tool_execution.selected_tool,
                    "input": state.tool_execution.tool_input,
                    "output": {},
                    "status": "failed",
                    "error": message,
                }
            )
        logger.error("Tool Execution Error: %s", message)
        return BidCopilotState.model_validate(
            self._deep_merge(
                state.model_dump(mode="python"),
                {
                    "execution": {"status": "tool_failed", "errors": errors},
                    "tool_execution": {"tool_history": tool_history},
                    "output": {
                        "final_response": "I could not complete the requested workflow."
                    },
                },
            )
        )

    @classmethod
    def _deep_merge(cls, base: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
        merged = dict(base)
        for key, value in patch.items():
            if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
                merged[key] = cls._deep_merge(merged[key], value)
            else:
                merged[key] = value
        return merged

    @staticmethod
    def _business_output_patch(
        tool_name: str,
        tool_output: dict[str, Any],
    ) -> dict[str, Any]:
        produced_outputs = tool_output.get("produced_outputs", [])
        patch: dict[str, Any] = {}
        for output_name in produced_outputs:
            if output_name not in BUSINESS_OUTPUT_FIELDS:
                continue
            value = tool_output.get(output_name)
            if value is None:
                value = {
                    "status": "placeholder",
                    "source_tool": tool_name,
                }
            if output_name == "opportunity_score":
                value.setdefault("recommendation", "PENDING")
            patch[output_name] = value
        return patch

    @staticmethod
    def _retrieval_output_patch(tool_output: dict[str, Any]) -> dict[str, Any]:
        produced_outputs = tool_output.get("produced_outputs", [])
        return {
            output_name: tool_output[output_name]
            for output_name in produced_outputs
            if output_name in RETRIEVAL_OUTPUT_FIELDS and output_name in tool_output
        }
