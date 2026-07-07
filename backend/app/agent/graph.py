from __future__ import annotations

from typing import Any, Optional

from langgraph.graph import END, START, StateGraph

from backend.app.core.config import Settings, get_settings
from backend.app.core.logging import get_logger

from .environment import EnvironmentCheckNode
from .planner import PlannerNode
from .state import BidCopilotState
from .tool_executor import ToolExecutorNode
from .tool_registry import ToolRegistry, create_default_tool_registry
from .workflow import Workflow

logger = get_logger(__name__)


class GraphBuilder:
    def __init__(
        self,
        tool_registry: Optional[ToolRegistry] = None,
        settings: Optional[Settings] = None,
        checkpointer: Optional[Any] = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._tool_registry = tool_registry or create_default_tool_registry()
        self._checkpointer = checkpointer
        self._workflow = Workflow(
            environment_node=EnvironmentCheckNode(settings=self._settings),
            planner_node=PlannerNode(self._tool_registry),
            tool_executor_node=ToolExecutorNode(self._tool_registry),
            tool_registry=self._tool_registry,
            settings=self._settings,
        )

    def build(self):
        logger.info("Building LangGraph orchestration graph")
        graph = StateGraph(BidCopilotState)
        graph.add_node("environment_check", self._environment_check)
        graph.add_node("planner", self._planner)
        graph.add_node("tool_executor", self._tool_executor)
        graph.add_node("final_response", self._final_response)

        graph.add_edge(START, "environment_check")
        graph.add_edge("environment_check", "planner")
        graph.add_conditional_edges(
            "planner",
            self._route_after_planner,
            {
                "tool_executor": "tool_executor",
                "final_response": "final_response",
            },
        )
        graph.add_conditional_edges(
            "tool_executor",
            self._route_after_tool_executor,
            {
                "planner": "planner",
                "final_response": "final_response",
            },
        )
        graph.add_edge("final_response", END)
        return graph.compile(checkpointer=self._checkpointer)

    def _environment_check(self, state: BidCopilotState) -> BidCopilotState:
        return self._workflow.environment_node.run(state)

    def _planner(self, state: BidCopilotState) -> BidCopilotState:
        return self._workflow.planner_node.run(state)

    def _tool_executor(self, state: BidCopilotState) -> BidCopilotState:
        return self._workflow.tool_executor_node.run(state)

    def _final_response(self, state: BidCopilotState) -> BidCopilotState:
        return self._workflow.final_response(state)

    @staticmethod
    def _route_after_planner(state: BidCopilotState) -> str:
        return Workflow.route_after_planner(state)

    @staticmethod
    def _route_after_tool_executor(state: BidCopilotState) -> str:
        return Workflow.route_after_tool_executor(state)


def build_graph(checkpointer: Optional[Any] = None):
    return GraphBuilder(checkpointer=checkpointer).build()
