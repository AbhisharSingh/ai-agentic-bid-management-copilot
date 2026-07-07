from __future__ import annotations

import json
import uuid
from typing import Any

from pydantic import ValidationError

from .state import BidCopilotState


class StateManagerError(RuntimeError):
    pass


class StateManager:
    def create_initial_state(
        self,
        workspace_id: str,
        session_id: str | None = None,
        user_id: str | None = None,
        user_query: str | None = None,
    ) -> BidCopilotState:
        return BidCopilotState(
            session_id=session_id or str(uuid.uuid4()),
            user_id=user_id,
            workspace_id=workspace_id,
            conversation={"user_query": user_query},
        )

    def update_state(self, state: BidCopilotState, **updates: Any) -> BidCopilotState:
        return self.merge_state(state, updates)

    def reset_state(self, state: BidCopilotState) -> BidCopilotState:
        return self.create_initial_state(
            workspace_id=state.workspace_id,
            session_id=state.session_id,
            user_id=state.user_id,
        )

    def serialize_state(self, state: BidCopilotState) -> str:
        return state.model_dump_json()

    def deserialize_state(self, payload: str | dict[str, Any]) -> BidCopilotState:
        try:
            if isinstance(payload, str):
                data = json.loads(payload)
            else:
                data = payload
            return BidCopilotState.model_validate(data)
        except (json.JSONDecodeError, ValidationError) as exc:
            raise StateManagerError("Invalid serialized state") from exc

    def merge_state(
        self,
        state: BidCopilotState,
        partial_state: BidCopilotState | dict[str, Any],
    ) -> BidCopilotState:
        base_data = state.model_dump(mode="python")
        patch_data = (
            partial_state.model_dump(mode="python", exclude_unset=True)
            if isinstance(partial_state, BidCopilotState)
            else partial_state
        )
        merged_data = self._deep_merge(base_data, patch_data)
        return BidCopilotState.model_validate(merged_data)

    def validate_state(self, state: BidCopilotState | dict[str, Any]) -> bool:
        try:
            if isinstance(state, BidCopilotState):
                BidCopilotState.model_validate(state.model_dump(mode="python"))
            else:
                BidCopilotState.model_validate(state)
            return True
        except ValidationError:
            return False

    @classmethod
    def _deep_merge(
        cls,
        base: dict[str, Any],
        patch: dict[str, Any],
    ) -> dict[str, Any]:
        merged = dict(base)
        for key, value in patch.items():
            if (
                key in merged
                and isinstance(merged[key], dict)
                and isinstance(value, dict)
            ):
                merged[key] = cls._deep_merge(merged[key], value)
            else:
                merged[key] = value
        return merged
