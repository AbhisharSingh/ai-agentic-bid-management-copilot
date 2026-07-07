import tempfile
import unittest
from pathlib import Path

from backend.app.agent.environment import EnvironmentCheckNode
from backend.app.agent.graph import GraphBuilder
from backend.app.agent.planner import PlannerNode
from backend.app.agent.state_manager import StateManager
from backend.app.agent.tool_executor import ToolExecutorNode
from backend.app.agent.tool_registry import ToolRegistry, ToolSpec, create_default_tool_registry
from backend.app.agent.workflow import Workflow
from backend.app.core.config import Settings
from backend.app.workspace.workspace_models import WorkspaceContext


class FakeWorkspaceManager:
    def __init__(self, valid=True, active_rfp="rfp.md") -> None:
        self.valid = valid
        self.context = WorkspaceContext(
            workspace_id="workspace-1",
            workspace_name="ABC Bank Bid",
            uploaded_documents=[active_rfp] if active_rfp else [],
            parsed_documents=["rfp.json"] if active_rfp else [],
            generated_reports=[],
            memory_summary="Previous discussion",
            active_rfp=active_rfp,
        )

    def validate_workspace(self, workspace_id):
        return self.valid and workspace_id == "workspace-1"

    def get_workspace_context(self, workspace_id):
        if not self.validate_workspace(workspace_id):
            raise RuntimeError("invalid workspace")
        return self.context


class FakeCollection:
    def __init__(self, count: int) -> None:
        self._count = count

    def count(self) -> int:
        return self._count


class FakeCollectionManager:
    def __init__(self, count: int) -> None:
        self._count = count

    def get(self, collection_name):
        del collection_name
        return FakeCollection(self._count)


class AgentOrchestrationTest(unittest.TestCase):
    def setUp(self) -> None:
        self.state_manager = StateManager()
        self.state = self.state_manager.create_initial_state(
            workspace_id="workspace-1",
            session_id="session-1",
            user_query="Summarize the RFP",
        )

    def test_environment_check_node(self) -> None:
        node = EnvironmentCheckNode(
            workspace_manager=FakeWorkspaceManager(),
            collection_manager=FakeCollectionManager(count=3),
        )

        updated = node.run(self.state)

        self.assertEqual(updated.execution.status, "environment_checked")
        self.assertTrue(updated.execution.environment_status["workspace_available"])
        self.assertTrue(updated.execution.environment_status["company_knowledge_available"])
        self.assertEqual(updated.documents.active_rfp, "rfp.md")
        self.assertEqual(updated.conversation.conversation_summary, "Previous discussion")

    def test_environment_check_requires_seeded_chroma_collection(self) -> None:
        node = EnvironmentCheckNode(
            workspace_manager=FakeWorkspaceManager(),
            collection_manager=FakeCollectionManager(count=0),
        )

        updated = node.run(self.state)

        self.assertFalse(updated.execution.environment_status["company_knowledge_available"])
        self.assertIn("Company knowledge base is missing", updated.execution.warnings)

    def test_general_question_bypasses_workspace_validation(self) -> None:
        registry = create_default_tool_registry()
        planner = PlannerNode(registry)
        state = self.state_manager.create_initial_state(
            workspace_id="missing-workspace",
            session_id="session-1",
            user_query="What is a compliance matrix?",
        )
        state = self.state_manager.merge_state(
            state,
            {
                "execution": {
                    "environment_status": {
                        "workspace_available": False,
                        "company_knowledge_available": False,
                    }
                }
            },
        )

        planned = planner.run(state)

        self.assertEqual(planned.planning.intent, "general_question")
        self.assertIsNone(planned.tool_execution.selected_tool)
        self.assertEqual(planned.execution.status, "ready_for_response")

    def test_planner_creates_execution_plan_without_executing_tool(self) -> None:
        registry = create_default_tool_registry()
        planner = PlannerNode(registry)
        state = self.state_manager.merge_state(
            self.state,
            {
                "documents": {"active_rfp": "rfp.md"},
                "execution": {
                    "environment_status": {
                        "workspace_available": True,
                        "rfp_available": True,
                        "workspace_context_available": True,
                        "company_knowledge_available": True,
                        "conversation_history_available": False,
                        "required_documents_available": True,
                    }
                },
            },
        )

        planned = planner.run(state)

        self.assertEqual(planned.planning.intent, "rfp")
        self.assertEqual(planned.tool_execution.selected_tool, "rfp_tool")
        self.assertEqual(planned.tool_execution.tool_history, [])

    def test_planner_creates_ordered_pricing_execution_plan(self) -> None:
        registry = create_default_tool_registry()
        planner = PlannerNode(registry)
        state = self.state_manager.merge_state(
            self.state_manager.create_initial_state(
                workspace_id="workspace-1",
                session_id="session-1",
                user_query="Estimate pricing for this bid",
            ),
            {
                "documents": {"active_rfp": "rfp.md"},
                "execution": {
                    "environment_status": {
                        "workspace_available": True,
                        "rfp_available": True,
                        "workspace_context_available": True,
                        "company_knowledge_available": True,
                        "required_documents_available": True,
                    }
                },
            },
        )

        planned = planner.run(state)

        self.assertEqual(planned.planning.intent, "pricing")
        self.assertEqual(
            planned.planning.pending_steps,
            [
                "rfp_tool",
                "knowledge_tool",
                "compliance_tool",
                "gap_tool",
                "risk_tool",
                "opportunity_tool",
                "pricing_tool",
            ],
        )

    def test_planner_creates_ordered_compliance_execution_plan(self) -> None:
        planned = self._plan_for_query("Generate compliance matrix")

        self.assertEqual(planned.planning.intent, "compliance")
        self.assertEqual(
            planned.planning.pending_steps,
            ["rfp_tool", "knowledge_tool", "compliance_tool"],
        )

    def test_planner_creates_ordered_risk_execution_plan(self) -> None:
        planned = self._plan_for_query("Generate risk report")

        self.assertEqual(planned.planning.intent, "risk")
        self.assertEqual(
            planned.planning.pending_steps,
            [
                "rfp_tool",
                "knowledge_tool",
                "compliance_tool",
                "gap_tool",
                "risk_tool",
            ],
        )

    def test_planner_creates_ordered_opportunity_execution_plan(self) -> None:
        planned = self._plan_for_query("Generate opportunity score")

        self.assertEqual(planned.planning.intent, "opportunity")
        self.assertEqual(
            planned.planning.pending_steps,
            [
                "rfp_tool",
                "knowledge_tool",
                "compliance_tool",
                "gap_tool",
                "risk_tool",
                "opportunity_tool",
            ],
        )

    def test_planner_creates_ordered_clarification_execution_plan(self) -> None:
        planned = self._plan_for_query("Generate clarification questions")

        self.assertEqual(planned.planning.intent, "clarification")
        self.assertEqual(
            planned.planning.pending_steps,
            [
                "rfp_tool",
                "knowledge_tool",
                "compliance_tool",
                "gap_tool",
                "risk_tool",
                "clarification_tool",
            ],
        )

    def test_tool_registry_contains_placeholder_tools(self) -> None:
        registry = create_default_tool_registry()

        self.assertIn("rfp_tool", registry.names())
        self.assertIn("memory_tool", registry.names())
        self.assertIn("pricing_tool", registry.names())
        self.assertIn("proposal_tool", registry.names())
        self.assertIn("clarification_tool", registry.names())
        self.assertIn("report_tool", registry.names())
        self.assertIn("explainability_tool", registry.names())
        self.assertEqual(len(registry.names()), 12)

    def test_tool_executor_executes_mock_tool_and_updates_state(self) -> None:
        registry = ToolRegistry()
        registry.register(
            ToolSpec(
                name="mock_tool",
                description="Mock tool",
                required_inputs=["workspace_id"],
                produced_outputs=["mock_output"],
            ),
            lambda state, tool_input: {"mock_output": tool_input["workspace_id"]},
        )
        state = self.state_manager.merge_state(
            self.state,
            {
                "planning": {
                    "current_step": "mock_tool",
                    "pending_steps": ["mock_tool"],
                },
                "tool_execution": {
                    "selected_tool": "mock_tool",
                    "tool_input": {"workspace_id": "workspace-1"},
                },
            },
        )

        executed = ToolExecutorNode(registry).run(state)

        self.assertEqual(executed.execution.status, "tool_execution_complete")
        self.assertEqual(executed.planning.completed_steps, ["mock_tool"])
        self.assertEqual(executed.tool_execution.tool_output["mock_output"], "workspace-1")

    def test_tool_executor_retries_failure(self) -> None:
        calls = {"count": 0}
        registry = ToolRegistry()

        def flaky_tool(state, tool_input):
            del state, tool_input
            calls["count"] += 1
            if calls["count"] == 1:
                raise RuntimeError("temporary")
            return {"ok": True}

        registry.register(
            ToolSpec(
                name="flaky_tool",
                description="Flaky tool",
                required_inputs=["workspace_id"],
                produced_outputs=["ok"],
            ),
            flaky_tool,
        )
        state = self.state_manager.merge_state(
            self.state,
            {
                "planning": {
                    "current_step": "flaky_tool",
                    "pending_steps": ["flaky_tool"],
                },
                "tool_execution": {
                    "selected_tool": "flaky_tool",
                    "tool_input": {"workspace_id": "workspace-1"},
                },
            },
        )

        executed = ToolExecutorNode(registry, max_retries=1).run(state)

        self.assertEqual(calls["count"], 2)
        self.assertEqual(executed.execution.status, "tool_execution_complete")

    def test_tool_executor_blocks_pricing_until_opportunity_score_is_go(self) -> None:
        registry = create_default_tool_registry()
        state = self.state_manager.merge_state(
            self.state,
            {
                "planning": {
                    "current_step": "pricing_tool",
                    "pending_steps": ["pricing_tool"],
                },
                "tool_execution": {
                    "selected_tool": "pricing_tool",
                    "tool_input": {"workspace_id": "workspace-1"},
                },
                "business_analysis": {
                    "opportunity_score": {"recommendation": "NO-GO"},
                },
            },
        )

        executed = ToolExecutorNode(registry).run(state)

        self.assertEqual(executed.execution.status, "tool_failed")
        self.assertIn("Pricing is blocked", executed.execution.errors[-1])

    def test_tool_executor_blocks_proposal_without_pricing(self) -> None:
        registry = create_default_tool_registry()
        state = self.state_manager.merge_state(
            self.state,
            {
                "planning": {
                    "current_step": "proposal_tool",
                    "pending_steps": ["proposal_tool"],
                },
                "tool_execution": {
                    "selected_tool": "proposal_tool",
                    "tool_input": {"workspace_id": "workspace-1"},
                },
            },
        )

        executed = ToolExecutorNode(registry).run(state)

        self.assertEqual(executed.execution.status, "tool_failed")
        self.assertIn("pricing_estimate", executed.execution.errors[-1])

    def test_workflow_runs_environment_planner_executor_to_final_response(self) -> None:
        registry = create_default_tool_registry()
        workflow = Workflow(
            environment_node=EnvironmentCheckNode(
                workspace_manager=FakeWorkspaceManager(),
                collection_manager=FakeCollectionManager(count=3),
            ),
            planner_node=PlannerNode(registry),
            tool_executor_node=ToolExecutorNode(registry),
            tool_registry=registry,
        )

        final_state = workflow.run(self.state)

        self.assertEqual(final_state.execution.status, "completed")
        self.assertIn("completed successfully", final_state.output.final_response)
        self.assertEqual(final_state.planning.completed_steps, ["rfp_tool"])

    def test_graph_builder_compiles(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            settings = Settings(
                workspace_root=Path(tmp_dir) / "workspace",
                sqlite_db_path=Path(tmp_dir) / "db.sqlite",
                chroma_path=Path(tmp_dir) / "chroma",
            )
            graph = GraphBuilder(settings=settings).build()

        self.assertIsNotNone(graph)

    def _plan_for_query(self, query: str):
        registry = create_default_tool_registry()
        planner = PlannerNode(registry)
        state = self.state_manager.merge_state(
            self.state_manager.create_initial_state(
                workspace_id="workspace-1",
                session_id="session-1",
                user_query=query,
            ),
            {
                "documents": {"active_rfp": "rfp.md"},
                "execution": {
                    "environment_status": {
                        "workspace_available": True,
                        "rfp_available": True,
                        "workspace_context_available": True,
                        "company_knowledge_available": True,
                        "required_documents_available": True,
                    }
                },
            },
        )
        return planner.run(state)


if __name__ == "__main__":
    unittest.main()
