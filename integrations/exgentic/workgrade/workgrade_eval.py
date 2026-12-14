"""One message per prompt. Grade each of 15 work orders independently."""

import hashlib
import json
from pathlib import Path

from ...core.evaluator import Evaluator
from ...core.session import Session
from ...core.types import ActionType, BenchmarkResults, EmptyObservation, MessageAction, SessionScore
from .scoring import grade_orders

DATA = Path(__file__).with_name("prompts.jsonl")
# SHA-256 of the public prompts.jsonl exported by the study.
DIGEST = "b925c5c0bbb48f55b3311307e89cac159be4284c637eb5b5fc49c8e3c516ae09"  # pragma: allowlist secret


def tasks():
    data = DATA.read_bytes()
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("The five Workgrade prompts or keys have changed")
    return {row["condition"]: row for row in map(json.loads, data.splitlines())}


class WorkgradeSession(Session):
    def __init__(self, task_id, session_id=None):
        row = tasks()[task_id]
        self._task_id = task_id
        self._prompt = row["prompt"]
        self._key = json.loads(row["expected_json"])
        self._reply = None
        if session_id is not None:
            self._session_id = session_id
        super().__init__()

    @property
    def task(self):
        return self._prompt

    @property
    def context(self):
        return {}

    @property
    def task_id(self):
        return self._task_id

    @property
    def actions(self):
        return [
            ActionType(
                name="message",
                description="Return one JSON object with the decisions for all 15 orders.",
                cls=MessageAction,
                is_message=True,
                is_finish=True,
            )
        ]

    def start(self):
        return EmptyObservation()

    def step(self, action):
        if self.done():
            raise RuntimeError("Workgrade accepts a single final response")
        if action is None:
            return
        parts = action.to_action_list()
        if len(parts) != 1 or parts[0].name != "message":
            self._reply = ""
        else:
            self._reply = parts[0].arguments.content

    def done(self):
        return self._reply is not None

    def score(self):
        if not self.done():
            return SessionScore(score=0.0, success=False, is_finished=False)
        marks = grade_orders(self._reply, self._key)
        correct = sum(marks.values())
        return SessionScore(
            score=correct / len(marks),
            success=all(marks.values()),
            is_finished=True,
            session_metrics={"correct": correct, "decisions": len(marks)},
            session_metadata={"passed_by_job": marks},
        )

    def close(self):
        self.save_results(self.score().model_dump())


class WorkgradeEvaluator(Evaluator):
    def list_tasks(self):
        return list(tasks())

    def aggregate_sessions(self, sessions):
        correct = total = passed = 0
        graded = set()
        for index, paths in zip(sessions, self.get_sessions_paths(sessions), strict=True):
            if index.task_id in graded or index.task_id not in self.list_tasks():
                raise ValueError(f"Unexpected or duplicate Workgrade task {index.task_id}")
            result = SessionScore.model_validate_json(paths.benchmark_results.read_bytes())
            if not result.is_finished:
                raise ValueError(f"No final answer for {index.task_id}")
            counts = result.session_metrics
            marks = result.session_metadata["passed_by_job"]
            expected = json.loads(tasks()[index.task_id]["expected_json"])
            if (
                set(marks) != set(expected)
                or any(not isinstance(value, bool) for value in marks.values())
                or counts["decisions"] != 15
                or counts["correct"] != sum(marks.values())
                or result.score != counts["correct"] / 15
                or result.success != all(marks.values())
            ):
                raise ValueError(f"Inconsistent grading for {index.task_id}")
            graded.add(index.task_id)
            correct += counts["correct"]
            total += counts["decisions"]
            passed += int(result.success)
        if not total:
            raise ValueError("No completed Workgrade tasks to score")
        return BenchmarkResults(
            benchmark_name="workgrade",
            total_tasks=len(graded),
            score=correct / total,
            metrics={"correct": correct, "decisions": total, "perfect_batches": passed},
        )
