"""Run with an Exgentic interpreter after staging Workgrade."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from exgentic.benchmarks.workgrade import register, workgrade_eval
from exgentic.benchmarks.workgrade.workgrade_eval import (
    WorkgradeEvaluator,
    WorkgradeSession,
    tasks,
)
from exgentic.core.context import run_scope, session_scope
from exgentic.core.types import Message, MessageAction, SessionIndex
from exgentic.interfaces.registry import get_benchmark_subsets, load_benchmark
from replay import replay

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1] / "studies" / "record-changes" / "context-study.json"


def reply(body):
    return MessageAction(arguments=Message(content=body))


class CheckWorkgrade(unittest.TestCase):
    def setUp(self):
        register()
        self.benchmark = load_benchmark("workgrade")()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.enterContext(run_scope(run_id="test", output_dir=self.tmp.name))

    def test_registry(self):
        register()
        self.assertEqual(get_benchmark_subsets("workgrade"), ["changing_instructions"])
        self.assertEqual(self.benchmark.list_subsets(), ["changing_instructions"])
        self.assertEqual(WorkgradeEvaluator().list_tasks(), ["single", "history", "reverse", "update", "exceptions"])

    def test_five_reference_responses(self):
        indexes = []
        for name, row in tasks().items():
            with session_scope(name, name):
                instance = WorkgradeSession(name, name)
                self.assertEqual(instance.context, {})
                self.assertEqual(instance.task, row["prompt"])
                self.assertEqual(len(instance.actions), 1)
                self.assertTrue(instance.actions[0].is_message)
                self.assertTrue(instance.start().is_empty())
                self.assertFalse(instance.done())
                instance.step(reply(row["expected_json"]))
                self.assertTrue(instance.done() and instance.score().success)
                with self.assertRaises(RuntimeError):
                    instance.step(reply("{}"))
                instance.close()
                indexes.append(SessionIndex(task_id=name, session_id=name))
        aggregate = WorkgradeEvaluator().aggregate_sessions(indexes)
        self.assertEqual(aggregate.metrics, {"correct": 75, "decisions": 75, "perfect_batches": 5})
        self.assertEqual(aggregate.score, 1)
        with self.assertRaises(ValueError):
            WorkgradeEvaluator().aggregate_sessions(indexes + indexes[:1])

    def test_missing_response_and_wrong_answer_are_different(self):
        missing = WorkgradeSession("history", "absent")
        missing.step(None)
        self.assertFalse(missing.done() or missing.score().is_finished)
        missing.close()
        with self.assertRaises(ValueError):
            WorkgradeEvaluator().aggregate_sessions([SessionIndex(session_id="absent", task_id="history")])
        for n, content in enumerate(["{}", "unreadable", '{"a": {}, "a": {}}']):
            instance = WorkgradeSession("single", f"invalid-{n}")
            instance.step(reply(content))
            self.assertTrue(instance.done() and instance.score().is_finished)
            self.assertEqual(instance.score().score, 0.0)

    def test_infrastructure_errors_propagate(self):
        with self.assertRaises(KeyError):
            WorkgradeSession("invalid")
        with patch.object(workgrade_eval, "DATA", Path(self.tmp.name) / "absent"), self.assertRaises(FileNotFoundError):
            WorkgradeSession("history")
        with patch.object(workgrade_eval, "DIGEST", "corrupt"), self.assertRaises(ValueError):
            WorkgradeEvaluator().list_tasks()
        with self.assertRaises(FileNotFoundError):
            WorkgradeEvaluator().aggregate_sessions([SessionIndex(session_id="lost", task_id="history")])

    def test_independent_local_replay(self):
        runs = replay()
        self.assertEqual([r["correct_of_75"] for r in runs], [66, 71, 66])
        self.assertEqual([r["approval_checks"]["withdrawn"] for r in runs], [[0, 5], [5, 5], [0, 5]])
        for trial, report in enumerate(runs, 1):
            self.assertEqual(report["approval_checks"]["missing"], [5, 5])
            self.assertEqual(report["perfect_batches"], 1)
            self.assertEqual(
                list(report["arrival_minute_errors_with_right_record_and_action"].values()),
                [0, 480, 480, 480, 480],
            )
            record = json.loads((HERE / f"qwen-{trial:02}.json").read_bytes())
            for row in record["responses"]:
                name = row["condition"]
                session = WorkgradeSession(name, f"{trial}-{name}")
                session.step(reply(row["answer"]))
                score = session.score()
                self.assertEqual(score.session_metrics["correct"], report["by_condition"][name])
                missed = sorted(k for k, v in score.session_metadata["passed_by_job"].items() if not v)
                self.assertEqual(missed, report["misses"][name])

    def test_signed_text_replay(self):
        study = json.loads(STUDY.read_bytes())
        correct = batches = unreturned = decisions = 0
        for i, call in enumerate(study["calls"]):
            if not call.get("grades"):
                unreturned += 1
                continue
            name = "history" if call["variant"] in ("repeat2", "repeat3") else call["variant"]
            instance = WorkgradeSession(name, f"row-{i}")
            self.assertEqual(instance.task, study["prompts"][call["prompt_sha256"]])
            instance.step(reply(call["answer"]))
            marks = {grade["skill"]: grade["passed"] for grade in call["grades"]}
            self.assertEqual(instance.score().session_metadata["passed_by_job"], marks)
            batches += 1
            correct += sum(marks.values())
            decisions += len(marks)
        self.assertEqual((batches, decisions, correct, unreturned), (205, 3075, 2786, 5))

    @unittest.skipUnless(os.getenv("WORKGRADE_TEST_VENV"), "opt in to Exgentic installing its venv")
    def test_standard_runner(self):
        self.assertEqual(self.benchmark.resolve_runner(), "venv")
        evaluator = self.benchmark.get_evaluator()
        try:
            self.assertEqual(evaluator.list_tasks(), list(tasks()))
        finally:
            evaluator.close()
        for name, body, points in (
            ("single", tasks()["single"]["expected_json"], 15),
            ("reverse", "{}", 0),
            ("update", None, None),
        ):
            with session_scope(name, name):
                remote = self.benchmark.get_session(name, session_id=name)
                try:
                    self.assertEqual(remote.task, tasks()[name]["prompt"])
                    self.assertEqual(remote.context, {})
                    self.assertTrue(remote.start().is_empty())
                    remote.step(reply(body) if body is not None else None)
                    self.assertEqual(remote.done(), points is not None)
                    self.assertEqual(remote.score().session_metrics.get("correct"), points)
                finally:
                    remote.close()


if __name__ == "__main__":
    unittest.main()
