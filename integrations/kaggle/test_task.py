"""Run the actual SDK offline using a reference, invalid replies and original model answers."""

import contextlib
import io
import json
import math
import runpy
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path
from unittest.mock import patch

import kaggle_benchmarks as kbench
import nbformat
from build_task import CONDITIONS, SLUG, STUDY, build
from kaggle_benchmarks.actors.llms import LLMResponse
from kaggle_benchmarks.kaggle.client import KaggleClient


class Replay(kbench.LLMChat):
    """Local response fixture. No network provider or credentials are used."""

    def __init__(self, responses):
        super().__init__(name="local-replay")
        self.responses = responses
        self.sent = []

    def invoke(self, messages, system, **options):
        if len(messages) != 1 or system or options.get("tools"):
            raise ValueError("Prior messages, tools or added instructions in prompt")
        prompt = messages[0].content
        self.sent.append(prompt)
        return LLMResponse(content=self.responses[prompt])


class TestKaggleTask(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.base = Path(tmp.name)
        cls.out = cls.base / "generated"
        build(cls.out)
        cls.source = cls.out / (SLUG + ".py")
        study = json.loads((STUDY / "context-study.json").read_bytes())
        cls.calls = study["calls"]
        cls.prompts = {}
        cls.keys = {}
        for c in CONDITIONS:
            (sha,) = {r["prompt_sha256"] for r in cls.calls if r["variant"] == c}
            prompt = study["prompts"][sha]
            cls.prompts[c] = prompt
            cls.keys[c] = {t["skill"]: t["versions"][c]["expected"] for t in study["tasks"]}

    def execute(self, name, replies, expected, *, notebook=False):
        folder = self.base / name
        mock = Replay({self.prompts[c]: replies[c] for c in CONDITIONS})
        transcript = io.StringIO()
        with (
            patch.object(kbench, "llm", mock),
            patch.object(kbench, "client", KaggleClient(directory=folder)),
            contextlib.redirect_stdout(transcript),
        ):
            if notebook:
                doc = nbformat.read(self.source.with_suffix(".ipynb"), as_version=4)
                nbformat.validate(doc)
                code = []
                for cell in doc.cells:
                    if cell.cell_type == "code":
                        self.assertEqual(cell.outputs, [])
                        code.append(cell.source)
                script = self.base / "notebook.py"
                script.write_text("\n\n".join(code), encoding="utf-8")
                env = runpy.run_path(str(script))
            else:
                env = runpy.run_path(str(self.source))
        self.assertEqual(env["PROMPTS"], self.prompts)
        self.assertEqual(env["KEYS"], self.keys)
        self.assertEqual(mock.sent, list(self.prompts.values()))
        self.assertEqual(env["workgrade_run"].result, expected / 75)
        self.assertIn(f"{expected:2d}/75 decisions", transcript.getvalue())
        (path,) = folder.glob("*.run.json")
        run = json.loads(path.read_bytes())
        self.assertEqual(run["state"], "BENCHMARK_TASK_RUN_STATE_COMPLETED")
        (result,) = run["results"]
        numeric = result["numericResult"]
        self.assertNotIn("confidenceInterval", numeric)
        self.assertTrue(math.isclose(numeric.get("value", 0), expected / 75, abs_tol=1e-6))
        # The parent chat has no requests. Each nested chat starts from one exact prompt.
        sent = []
        for chat in run["conversations"]:
            for req in chat.get("requests", []):
                question, _ = req["contents"]
                self.assertEqual(question["role"], "CONTENT_ROLE_USER")
                (part,) = question["parts"]
                sent.append(part["text"])
        self.assertEqual(sent, mock.sent)
        return env

    def test_distributed_notebook(self):
        shipped = Path(__file__).with_name(SLUG + ".ipynb")
        self.assertEqual(self.source.with_suffix(".ipynb").read_bytes(), shipped.read_bytes())

    def test_reference_and_invalid(self):
        key = {c: json.dumps(v) for c, v in self.keys.items()}
        self.execute("reference", key, 75, notebook=True)
        self.execute("invalid", dict.fromkeys(CONDITIONS, "not JSON"), 0)
        self.execute("empty_object", dict.fromkeys(CONDITIONS, "{}"), 0)
        self.execute("missing_order", {**key, "single": "{}"}, 60)

    def test_grader_and_all_recorded_answers(self):
        key = {c: json.dumps(v) for c, v in self.keys.items()}
        env = self.execute("checks", key, 75)
        grade = env["grade"]
        by_model = defaultdict(dict)
        total = passed = missing = returned = 0
        for call in self.calls:
            if not call["grades"]:
                missing += 1
                continue
            c = call["variant"]
            group = c if c in CONDITIONS else "history"
            self.assertIn(c, (*CONDITIONS, "repeat2", "repeat3"))
            verdict = grade(call["answer"], self.keys[group])
            self.assertEqual(verdict, {item["skill"]: item["passed"] for item in call["grades"]})
            total += len(verdict)
            passed += sum(verdict.values())
            returned += 1
            if c in CONDITIONS:
                by_model[call["model"]][c] = call
        self.assertEqual((returned, total, passed, missing), (205, 3075, 2786, 5))
        scores = {}
        for i, (model, cases) in enumerate(by_model.items()):
            if len(cases) < len(CONDITIONS):
                continue
            score = sum(g["passed"] for call in cases.values() for g in call["grades"])
            replies = {c: call["answer"] for c, call in cases.items()}
            self.execute(f"replay-{i}", replies, score)
            scores[model] = score
        self.assertEqual(len(scores), 29)
        self.assertEqual(scores["gpt-5.6-luna"], 73)
        print("All 3,075 grades agree. 2,786 correct, five calls ungraded, 29 full SDK replays.")

    def test_missing_reply(self):
        folder = self.base / "incomplete"
        mock = Replay(dict.fromkeys(self.prompts.values(), "  "))
        with (
            patch.object(kbench, "llm", mock),
            patch.object(kbench, "client", KaggleClient(directory=folder)),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
            self.assertRaisesRegex(ValueError, "Run incomplete"),
        ):
            runpy.run_path(str(self.source))
        self.assertEqual(len(mock.sent), 1)
        for file in folder.glob("*.run.json"):
            run = json.loads(file.read_bytes())
            self.assertNotEqual(run["state"], "BENCHMARK_TASK_RUN_STATE_COMPLETED")
            self.assertFalse(any("numericResult" in result for result in run.get("results", [])))


if __name__ == "__main__":
    unittest.main()
