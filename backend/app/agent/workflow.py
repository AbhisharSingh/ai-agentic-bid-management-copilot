from __future__ import annotations

from typing import Literal
from typing import Optional

from backend.app.core.config import Settings, get_settings
from backend.app.core.logging import get_logger

from .environment import EnvironmentCheckNode
from .planner import PlannerNode
from .state import BidCopilotState
from .tool_executor import ToolExecutorNode
from .tool_registry import ToolRegistry, create_default_tool_registry

logger = get_logger(__name__)

RouteName = Literal["tool_executor", "planner", "final_response"]


class Workflow:
    def __init__(
        self,
        environment_node: Optional[EnvironmentCheckNode] = None,
        planner_node: Optional[PlannerNode] = None,
        tool_executor_node: Optional[ToolExecutorNode] = None,
        tool_registry: Optional[ToolRegistry] = None,
        settings: Optional[Settings] = None,
    ) -> None:
        app_settings = settings or get_settings()
        registry = tool_registry or create_default_tool_registry()
        self.environment_node = environment_node or EnvironmentCheckNode(
            settings=app_settings
        )
        self.planner_node = planner_node or PlannerNode(registry)
        self.tool_executor_node = tool_executor_node or ToolExecutorNode(registry)

    def run(self, state: BidCopilotState) -> BidCopilotState:
        logger.info("Workflow started")
        current_state = self.environment_node.run(state)
        current_state = self.planner_node.run(current_state)

        while self.route_after_planner(current_state) == "tool_executor":
            current_state = self.tool_executor_node.run(current_state)
            if self.route_after_tool_executor(current_state) == "final_response":
                break
            current_state = self.planner_node.run(current_state)

        return self.final_response(current_state)

    @staticmethod
    def route_after_planner(state: BidCopilotState) -> RouteName:
        if state.execution.errors:
            return "final_response"
        if state.execution.iteration_count >= state.execution.max_iterations:
            return "final_response"
        if state.tool_execution.selected_tool:
            return "tool_executor"
        return "final_response"

    @staticmethod
    def route_after_tool_executor(state: BidCopilotState) -> RouteName:
        if state.execution.errors:
            return "final_response"
        if state.execution.iteration_count >= state.execution.max_iterations:
            return "final_response"
        if state.planning.pending_steps:
            return "planner"
        return "final_response"

    @staticmethod
    def final_response(state: BidCopilotState) -> BidCopilotState:
        if state.output.final_response:
            final_response = state.output.final_response
        elif state.execution.status == "tool_execution_complete":
            final_response = (
                "The requested orchestration step completed. Business tool logic "
                "is still placeholder-only for this milestone."
            )
        elif state.execution.errors:
            final_response = "The orchestration workflow stopped because an error occurred."
        elif state.execution.iteration_count >= state.execution.max_iterations:
            final_response = "The orchestration workflow stopped after reaching the iteration limit."
        else:
            final_response = "The orchestration workflow completed."

        logger.info("Workflow completed with status=%s", state.execution.status)
        return BidCopilotState.model_validate(
            Workflow._deep_merge(
                state.model_dump(mode="python"),
                {
                    "output": {"final_response": final_response},
                    "execution": {"status": "completed" if not state.execution.errors else state.execution.status},
                },
            )
        )

    @classmethod
    def _deep_merge(cls, base: dict, patch: dict) -> dict:
        merged = dict(base)
        for key, value in patch.items():
            if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
                merged[key] = cls._deep_merge(merged[key], value)
            else:
                merged[key] = value
        return merged
