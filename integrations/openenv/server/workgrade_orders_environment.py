"""One prompt per episode, 15 equally weighted decisions."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from uuid import uuid4

from openenv.core.env_server.interfaces import Environment
from openenv.core.env_server.types import EnvironmentMetadata, State

from workgrade_orders.models import WorkgradeOrdersAction, WorkgradeOrdersObservation
from workgrade_orders.server.scoring import grade_orders

CONDITIONS = ("single", "history", "reverse", "update", "exceptions")
LABELS = ("One record", "Full history", "Reversed order", "New dates", "Exceptions")
DATA = Path(__file__).resolve().parent
INPUT_HASH = "b925c5c0bbb48f55b3311307e89cac159be4284c637eb5b5fc49c8e3c516ae09"


@lru_cache(maxsize=1)
def prompts() -> tuple:
    package = (DATA / "prompts.jsonl").read_bytes()
    if sha256(package).hexdigest() != INPUT_HASH:
        raise ValueError("The Workgrade prompt bundle failed its checksum.")
    rows = tuple(json.loads(line) for line in package.splitlines())
    if tuple(x["condition"] for x in rows) != CONDITIONS:
        raise ValueError("Unexpected condition order")
    for row in rows:
        if sha256(row["prompt"].encode()).hexdigest() != row["prompt_sha256"]:
            raise ValueError("Prompt hash mismatch")
        if len(json.loads(row["expected_json"])) != 15:
            raise ValueError("Expected 15 jobs")
    return rows


class WorkgradeOrdersEnvironment(
    Environment[WorkgradeOrdersAction, WorkgradeOrdersObservation, State]
):
    """Each WebSocket has its own selected condition and episode state."""

    SUPPORTS_CONCURRENT_SESSIONS = True

    def __init__(self):
        super().__init__()
        self._state = State()
        self._index = None

    def reset(self, seed=None, episode_id=None, **kwargs) -> WorkgradeOrdersObservation:
        # Seeds 0..4 choose the published order. Larger seeds wrap deterministically.
        self._index = (1 if seed is None else seed) % len(CONDITIONS)
        row = prompts()[self._index]
        self._state = State(episode_id=episode_id or str(uuid4()), step_count=0)
        return WorkgradeOrdersObservation(
            condition=row["condition"],
            prompt_sha256=row["prompt_sha256"],
            prompt=row["prompt"],
            done=False,
            reward=0.0,
        )

    def step(self, action: WorkgradeOrdersAction, **kwargs) -> WorkgradeOrdersObservation:
        if self._index is None or self._state.step_count:
            raise ValueError("Reset for a new prompt before grading another answer.")
        row = prompts()[self._index]
        grades = grade_orders(action.answer, json.loads(row["expected_json"]))
        correct = sum(grades.values())
        self._state.step_count = 1
        return WorkgradeOrdersObservation(
            condition=row["condition"],
            prompt_sha256=row["prompt_sha256"],
            correct=correct,
            grades=grades,
            reward=correct / len(grades),
            done=True,
        )

    @property
    def state(self) -> State:
        return self._state

    def get_metadata(self) -> EnvironmentMetadata:
        return EnvironmentMetadata(
            name="workgrade_orders",
            author="Workgrade Benchmarks by Utlyze",
            version="1.0.0",
            description="Find the current record, do the math and choose the action for each of 15 simulated jobs.",
            documentation_url="https://github.com/WorkgradeAI/workgrade-benchmarks/tree/main/integrations/openenv",
        )
