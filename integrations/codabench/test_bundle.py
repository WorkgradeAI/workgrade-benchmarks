"""Exercise the published five-prompt competition using only the public records."""

import importlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from build import CONDITIONS, HERE, STUDY, build

sys.path.insert(0, str(HERE / "scoring_program"))
try:
    orders = importlib.import_module("orders")
    scoring = importlib.import_module("scoring")
finally:
    sys.path.pop(0)


class TestExercise(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.base = Path(temp.name)
        cls.study = json.loads((STUDY / "context-study.json").read_bytes())
        built = cls.base / "artifacts"
        build(built)
        for name, directory, count in (("codabench", "hosted", 40), ("practice", "kit", 17)):
            with zipfile.ZipFile(built / f"workgrade-{name}.zip") as archive:
                assert not archive.testzip()
                assert len(set(archive.namelist())) == len(archive.namelist()) == count
                archive.extractall(cls.base / directory)
        cls.kit = cls.base / "kit"
        cls.hosted = cls.base / "hosted"
        cls.keys = json.loads((cls.kit / "expected.json").read_bytes())

    def test_same_material(self):
        for path in self.kit.rglob("*"):
            if path.is_file():
                other = self.hosted / "starting_kit" / path.relative_to(self.kit)
                self.assertEqual(path.read_bytes(), other.read_bytes())
        for name in ("orders.py", "scoring.py", "LICENSE"):
            self.assertEqual((self.kit / name).read_bytes(),
                             (self.hosted / "scoring_program" / name).read_bytes())
        self.assertEqual(self.keys, json.loads((self.hosted / "reference_data/expected.json").read_bytes()))

    def test_each_decision(self):
        by_sha = {}
        for condition in CONDITIONS:
            prompt = (self.kit / "prompts" / f"{condition}.txt").read_text(encoding="utf-8")
            self.assertEqual(prompt, (self.hosted / "public_data" / f"{condition}.txt").read_text(encoding="utf-8"))
            sha, = [s for s, text in self.study["prompts"].items() if text == prompt]
            by_sha[sha] = condition
        calls = correct = checked = missing = 0
        for call in self.study["calls"]:
            if not call["grades"]:
                missing += 1
                continue
            condition = by_sha[call["prompt_sha256"]]
            result = orders.grade(call["answer"], self.keys[condition])
            self.assertEqual(result, {g["skill"]: g["passed"] for g in call["grades"]})
            calls += 1
            checked += len(result)
            correct += sum(result.values())
        self.assertEqual((calls, checked, correct, missing), (205, 3075, 2786, 5))

    def test_kit(self):
        out = self.base / "example"
        subprocess.run([sys.executable, "-B", "check.py", "example", str(out)], cwd=self.kit, check=True)
        self.assertEqual(json.loads((out / "scores.json").read_bytes())["correct"], 60)
        self.assertEqual((out / "report.html").read_text(encoding="utf-8").count(">Pass</td>"), 60)
        with zipfile.ZipFile(out / "submission.zip") as compiled:
            self.assertEqual(set(compiled.namelist()), {n + ".txt" for n in CONDITIONS})
        with self.assertRaisesRegex(ValueError, "incomplete"):
            scoring.replies(out)

    def test_invalid_answers(self):
        key = self.keys["single"]
        job = next(iter(key))
        self.assertTrue(all(orders.grade(json.dumps(key), key).values()))
        bad = dict(key)
        bad[job] = [bad[job][0], True, bad[job][2]]
        self.assertEqual(sum(orders.grade(json.dumps(bad), key).values()), 14)
        for reply in ("[]", "unreadable", json.dumps(dict(key, unknown=42)),
                      "{" + json.dumps(job) + ":[], " + json.dumps(key)[1:]):
            self.assertFalse(any(orders.grade(reply, key).values()))

    def test_recorded_run(self):
        answers = {call["variant"]: call["answer"] for call in self.study["calls"]
                   if call["model"] == "gpt-5.6-luna" and call["variant"] in CONDITIONS}
        counts, details = scoring.evaluate(answers, self.keys)
        self.assertEqual([counts[c] for c in CONDITIONS], [14, 14, 15, 15, 15])
        self.assertEqual(counts["correct"], 73)
        self.assertEqual(sum(not details[c]["gap04"] for c in CONDITIONS), 2)


if __name__ == "__main__":
    unittest.main()
