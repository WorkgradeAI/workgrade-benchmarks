"""Five original Workgrade prompts with an independently checked public snapshot."""

import hashlib
import json
from functools import lru_cache
from pathlib import Path
from urllib.request import Request, urlopen

import verifiers.v1 as vf

from .scoring import grade_orders

SNAPSHOT = (
    "https://huggingface.co/datasets/Cryptojim/workgrade-record-changes/resolve/"
    "350780ca784ee570de9dfac23ac74f133c89f823/data/prompts.jsonl"
)
SHA256 = "b925c5c0bbb48f55b3311307e89cac159be4284c637eb5b5fc49c8e3c516ae09"
CONDITIONS = {
    "single": "One applicable record",
    "history": "Full history",
    "reverse": "Reversed records",
    "update": "Revised effective dates",
    "exceptions": "Approval exceptions",
}


@lru_cache(maxsize=1)
def prompts(source: Path | None = None) -> tuple[dict, ...]:
    """Use a local or hosted copy of the same five signed inputs."""
    if source is None:
        request = Request(SNAPSHOT, headers={"User-Agent": "Workgrade-evaluation/1.0"})
        with urlopen(request, timeout=45) as response:
            data = response.read()
    else:
        data = source.read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("Expected the original Workgrade prompts.jsonl snapshot.")
    rows = tuple(json.loads(line) for line in data.splitlines())
    if [r["condition"] for r in rows] != list(CONDITIONS):
        raise ValueError("Expected five Workgrade conditions in the original order.")
    for row in rows:
        if hashlib.sha256(row["prompt"].encode()).hexdigest() != row["prompt_sha256"]:
            raise ValueError("Prompt hash does not match the signed study.")
        if len(json.loads(row["expected_json"])) != 15:
            raise ValueError("Expected 15 decisions per prompt.")
    return rows


class Orders(vf.TaskData):
    expected_json: str


class WorkOrdersTask(vf.Task[Orders]):
    def decisions(self, reply: str) -> dict[str, bool]:
        return grade_orders(reply, json.loads(self.data.expected_json))

    @vf.reward
    async def work_order_accuracy(self, trace: vf.Trace) -> float:
        grades = self.decisions(trace.last_reply)
        return sum(grades.values()) / len(grades)

    async def validate(self, runtime: vf.Runtime) -> bool:
        del runtime  # This text-only task does not run a solver or start a container.
        gold = self.decisions(self.data.expected_json)
        return (
            len(gold) == 15
            and all(gold.values())
            and not any(self.decisions("").values())
        )


class WorkgradeConfig(vf.TasksetConfig):
    """Optionally read a local copy of the pinned public data."""

    source: Path | None = None


class WorkgradeRecordChanges(vf.Taskset[WorkOrdersTask, WorkgradeConfig]):
    def load(self) -> list[WorkOrdersTask]:
        return [
            WorkOrdersTask(
                Orders(
                    id=row["condition"],
                    name=CONDITIONS[row["condition"]],
                    prompt=row["prompt"],
                    expected_json=row["expected_json"],
                ),
                self.config.task,
            )
            for row in prompts(self.config.source)
        ]
