import json
import unittest

from pydantic import ValidationError

import backend.app.agent as agent_package
from backend.app.agent import BidCopilotState, StateManager
from backend.app.agent.state_models import ConversationState
from backend.app.workspace.workspace_models import WorkspaceContext


class AgentStateTest(unittest.TestCase):
    def setUp(self) -> None:
        self.manager = StateManager()

    def test_state_creation(self) -> None:
        state = self.manager.create_initial_state(
            workspace_id="workspace-1",
            session_id="session-1",
            user_id="user-1",
            user_query="Summarize this RFP",
        )

        self.assertEqual(state.session_id, "session-1")
        self.assertEqual(state.user_id, "user-1")
        self.assertEqual(state.workspace_id, "workspace-1")
        self.assertEqual(state.conversation.user_query, "Summarize this RFP")
        self.assertEqual(state.execution.status, "initialized")

    def test_serialization(self) -> None:
        state = self.manager.create_initial_state("workspace-1", session_id="session-1")

        serialized = self.manager.serialize_state(state)
        payload = json.loads(serialized)

        self.assertEqual(payload["session_id"], "session-1")
        self.assertEqual(payload["workspace_id"], "workspace-1")

    def test_deserialization(self) -> None:
        state = self.manager.create_initial_state("workspace-1", session_id="session-1")
        serialized = self.manager.serialize_state(state)

        restored = self.manager.deserialize_state(serialized)

        self.assertEqual(restored, state)

    def test_merge_state(self) -> None:
        state = self.manager.create_initial_state("workspace-1", session_id="session-1")

        merged = self.manager.merge_state(
            state,
            {
                "planning": {
                    "intent": "analyze_rfp",
                    "pending_steps": ["parse_rfp"],
                },
                "execution": {"status": "running"},
            },
        )

        self.assertEqual(merged.planning.intent, "analyze_rfp")
        self.assertEqual(merged.planning.pending_steps, ["parse_rfp"])
        self.assertEqual(merged.execution.status, "running")
        self.assertEqual(state.execution.status, "initialized")

    def test_update_state_validates_nested_models(self) -> None:
        state = self.manager.create_initial_state("workspace-1", session_id="session-1")

        updated = self.manager.update_state(
            state,
            conversation={"user_query": "Updated query"},
        )

        self.assertIsInstance(updated.conversation, ConversationState)
        self.assertEqual(updated.conversation.user_query, "Updated query")

    def test_agent_package_exports_state_without_orchestration_imports(self) -> None:
        self.assertIn("BidCopilotState", agent_package.__all__)
        self.assertIn("StateManager", agent_package.__all__)
        self.assertNotIn("GraphBuilder", agent_package.__all__)
        self.assertFalse(hasattr(agent_package, "GraphBuilder"))

    def test_validation(self) -> None:
        state = self.manager.create_initial_state("workspace-1", session_id="session-1")

        self.assertTrue(self.manager.validate_state(state))
        self.assertFalse(self.manager.validate_state({"session_id": "missing-workspace"}))

    def test_reset_state(self) -> None:
        state = self.manager.create_initial_state(
            "workspace-1",
            session_id="session-1",
            user_query="Original query",
        )
        state = self.manager.merge_state(
            state,
            {
                "execution": {"status": "running"},
                "conversation": {"conversation_summary": "Prior discussion"},
            },
        )

        reset = self.manager.reset_state(state)

        self.assertEqual(reset.session_id, "session-1")
        self.assertEqual(reset.workspace_id, "workspace-1")
        self.assertEqual(reset.execution.status, "initialized")
        self.assertIsNone(reset.conversation.user_query)
        self.assertIsNone(reset.conversation.conversation_summary)

    def test_workspace_context_is_json_serializable(self) -> None:
        context = WorkspaceContext(
            workspace_id="workspace-1",
            workspace_name="ABC Bank Bid",
            uploaded_documents=["rfp.md"],
            parsed_documents=["rfp.json"],
            generated_reports=[],
            active_rfp="rfp.md",
        )
        state = self.manager.create_initial_state("workspace-1", session_id="session-1")
        state = self.manager.merge_state(
            state,
            {"workspace": {"workspace_context": context.model_dump(mode="python")}},
        )

        serialized = self.manager.serialize_state(state)
        restored = self.manager.deserialize_state(serialized)

        self.assertEqual(
            restored.workspace.workspace_context.workspace_name,
            "ABC Bank Bid",
        )

    def test_confidence_score_validation(self) -> None:
        with self.assertRaises(ValidationError):
            BidCopilotState(
                session_id="session-1",
                workspace_id="workspace-1",
                output={"confidence_score": 1.5},
            )


if __name__ == "__main__":
    unittest.main()
