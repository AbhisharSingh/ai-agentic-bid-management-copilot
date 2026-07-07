from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from pydantic import BaseModel, Field

from backend.app.core.logging import get_logger

from .state import BidCopilotState

logger = get_logger(__name__)

ToolFunction = Callable[[BidCopilotState, dict[str, Any]], dict[str, Any]]


class ToolSpec(BaseModel):
    name: str
    description: str
    required_inputs: list[str] = Field(default_factory=list)
    produced_outputs: list[str] = Field(default_factory=list)


class RegisteredTool(BaseModel):
    spec: ToolSpec
    function: ToolFunction

    model_config = {"arbitrary_types_allowed": True}


class ToolRegistryError(RuntimeError):
    pass


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, RegisteredTool] = {}

    def register(self, spec: ToolSpec, function: Optional[ToolFunction] = None) -> None:
        if spec.name in self._tools:
            raise ToolRegistryError(f"Tool already registered: {spec.name}")
        self._tools[spec.name] = RegisteredTool(
            spec=spec,
            function=function or self._placeholder_tool(spec),
        )
        logger.info("Registered tool: %s", spec.name)

    def get(self, name: str) -> RegisteredTool:
        try:
            return self._tools[name]
        except KeyError as exc:
            raise ToolRegistryError(f"Unknown tool: {name}") from exc

    def list_tools(self) -> list[ToolSpec]:
        return [registered.spec for registered in self._tools.values()]

    def names(self) -> list[str]:
        return list(self._tools.keys())

    def has_tool(self, name: str) -> bool:
        return name in self._tools

    @staticmethod
    def _placeholder_tool(spec: ToolSpec) -> ToolFunction:
        def _tool(state: BidCopilotState, tool_input: dict[str, Any]) -> dict[str, Any]:
            del state
            return {
                "tool_name": spec.name,
                "status": "placeholder_executed",
                "message": (
                    f"{spec.name} is registered for orchestration testing. "
                    "Business logic is not implemented yet."
                ),
                "received_input": tool_input,
                "produced_outputs": spec.produced_outputs,
            }

        return _tool


def create_default_tool_registry() -> ToolRegistry:
    from backend.app.tools.clarification import create_clarification_tool
    from backend.app.tools.company_knowledge import create_knowledge_tool
    from backend.app.tools.compliance import create_compliance_tool
    from backend.app.tools.explainability import create_explainability_tool
    from backend.app.tools.gap_analysis import create_gap_tool
    from backend.app.tools.opportunity import create_opportunity_tool
    from backend.app.tools.pricing import create_pricing_tool
    from backend.app.tools.proposal import create_proposal_tool
    from backend.app.tools.report_generator import create_report_tool
    from backend.app.tools.rfp_analysis import create_rfp_tool
    from backend.app.tools.risk import create_risk_tool

    registry = ToolRegistry()
    tool_definitions: list[tuple[ToolSpec, Optional[ToolFunction]]] = [
        (
            ToolSpec(
            name="rfp_tool",
            description="Structured RFP analysis.",
            required_inputs=["workspace_id", "active_rfp"],
            produced_outputs=["rfp_summary"],
            ),
            create_rfp_tool(),
        ),
        (
            ToolSpec(
            name="knowledge_tool",
            description="Company and workspace knowledge retrieval.",
            required_inputs=["workspace_id", "query"],
            produced_outputs=["retrieved_chunks", "retrieval_sources"],
            ),
            create_knowledge_tool(),
        ),
        (
            ToolSpec(
            name="compliance_tool",
            description="Compliance matrix generation.",
            required_inputs=["workspace_id", "rfp_summary"],
            produced_outputs=["compliance_matrix"],
            ),
            create_compliance_tool(),
        ),
        (
            ToolSpec(
            name="gap_tool",
            description="Gap analysis.",
            required_inputs=["workspace_id", "compliance_matrix"],
            produced_outputs=["gap_analysis"],
            ),
            create_gap_tool(),
        ),
        (
            ToolSpec(
            name="risk_tool",
            description="Risk assessment.",
            required_inputs=["workspace_id", "rfp_summary", "compliance_matrix"],
            produced_outputs=["risk_report"],
            ),
            create_risk_tool(),
        ),
        (
            ToolSpec(
            name="opportunity_tool",
            description="Opportunity qualification.",
            required_inputs=["workspace_id", "compliance_matrix", "risk_report"],
            produced_outputs=["opportunity_score"],
            ),
            create_opportunity_tool(),
        ),
        (
            ToolSpec(
            name="pricing_tool",
            description="Pricing estimation.",
            required_inputs=["workspace_id", "opportunity_score", "risk_report"],
            produced_outputs=["pricing_estimate", "explainability"],
            ),
            create_pricing_tool(),
        ),
        (
            ToolSpec(
            name="proposal_tool",
            description="Proposal generation.",
            required_inputs=["workspace_id", "rfp_summary", "compliance_matrix", "risk_report", "pricing_estimate"],
            produced_outputs=["proposal_draft", "explainability"],
            ),
            create_proposal_tool(),
        ),
        (
            ToolSpec(
            name="clarification_tool",
            description="Clarification question generation.",
            required_inputs=["workspace_id", "rfp_summary", "compliance_matrix", "gap_analysis", "risk_report"],
            produced_outputs=["clarification_questions"],
            ),
            create_clarification_tool(),
        ),
        (
            ToolSpec(
            name="explainability_tool",
            description="Explainability layer for recommendations.",
            required_inputs=["workspace_id", "reasoning"],
            produced_outputs=["explainability"],
            ),
            create_explainability_tool(),
        ),
        (
            ToolSpec(
            name="report_tool",
            description="Structured report generation.",
            required_inputs=["workspace_id", "rfp_summary"],
            produced_outputs=["report_bundle", "explainability"],
            ),
            create_report_tool(),
        ),
        (
            ToolSpec(
            name="memory_tool",
            description="Placeholder for future workspace memory updates.",
            required_inputs=["workspace_id"],
            produced_outputs=["workspace_memory", "conversation_memory"],
            ),
            None,
        ),
    ]
    for spec, function in tool_definitions:
        registry.register(spec, function)
    return registry
