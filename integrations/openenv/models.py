"""Typed messages for one 15-job Workgrade prompt."""
from openenv.core.env_server.types import Action, Observation
from pydantic import Field


class WorkgradeOrdersAction(Action):
    answer: str = Field(description="The model's entire JSON reply as unedited text.")


class WorkgradeOrdersObservation(Observation):
    condition: str
    prompt_sha256: str
    prompt: str = ""
    correct: int | None = None
    total: int = 15
    grades: dict[str, bool] = Field(default_factory=dict)
