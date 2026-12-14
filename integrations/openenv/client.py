"""Use one independent OpenEnv session per evaluation."""
from openenv.core import EnvClient
from openenv.core.client_types import StepResult
from openenv.core.env_server.types import State

from .models import WorkgradeOrdersAction, WorkgradeOrdersObservation


class WorkgradeOrdersEnv(EnvClient[WorkgradeOrdersAction, WorkgradeOrdersObservation, State]):
    """Reset with a seed from 0 to 4. Step once with the unedited reply."""

    def _step_payload(self, action: WorkgradeOrdersAction) -> dict:
        return {"answer": action.answer}

    def _parse_result(self, payload: dict) -> StepResult[WorkgradeOrdersObservation]:
        fields = dict(payload["observation"])
        fields.update(done=payload["done"], reward=payload.get("reward"))
        return StepResult(
            observation=WorkgradeOrdersObservation.model_validate(fields),
            reward=payload.get("reward"),
            done=payload["done"],
            metadata=payload.get("metadata"),
        )

    def _parse_state(self, payload: dict) -> State:
        return State.model_validate(payload)
