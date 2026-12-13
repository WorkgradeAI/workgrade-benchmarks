"""Reconstruct the released cases and scores independently from CSV."""

import csv
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from export import ROOT, export


def read(folder, name):
    with (folder / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


class TestWaveOne(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as parent:
            dest = Path(parent) / "wave1"
            export(dest)
            cases = read(dest, "cases.csv")
            scores = read(dest, "scores.csv")
            parts = read(dest, "suite_scores.csv")
            self.assertEqual((len(cases), len(scores), len(parts)), (72, 23, 92))
            self.assertEqual(len({row["case_id"] for row in cases}), 72)
            self.assertEqual(
                hashlib.sha256((dest / "README.txt").read_bytes()).hexdigest(),
                "a5a7be457560497a07c5752f34906bb87aef331a536d44cd74fd9d10dbde7fbd",
            )
            self.assertEqual((dest / "LICENSE-DATASET.txt").read_bytes(), (ROOT / "LICENSE-DATASET").read_bytes())
            for table in (cases, scores, parts):
                for record in table:
                    for cell in record.values():
                        self.assertFalse(cell.lstrip().startswith(("=", "+", "-", "@")))

            release = json.loads((ROOT / "results" / "catalog.json").read_bytes())
            for suite in release["suites"].values():
                suite_id = suite["workgrade_id"]
                original = json.loads((ROOT / "suites-public" / (suite_id + ".json")).read_bytes())
                recovered = []
                for row in cases:
                    if row["workgrade_id"] != suite_id:
                        continue
                    case = {}
                    for name, value in row.items():
                        if name.endswith("_json"):
                            case[name[:-5]] = json.loads(value)
                        elif name == "approval_gate_required":
                            case[name] = {"True": True, "False": False}[value]
                        elif name == "pass_threshold":
                            case[name] = int(value)
                        elif name not in ("workgrade_id", "suite"):
                            case[name] = value
                    recovered.append(case)
                self.assertEqual(recovered, original["cases"])

            groups = {}
            for part in parts:
                key = part["model_id"], part["condition"]
                group = groups.setdefault(key, {})
                self.assertNotIn(part["workgrade_id"], group)
                group[part["workgrade_id"]] = float(part["score_out_of_100"])
            index = {(r["model_id"], r["condition"]): r for r in scores}
            self.assertEqual(len(index), 23)
            self.assertEqual(set(index), set(groups))
            for mode, n in [("bare", 12), ("equipped", 11)]:
                self.assertEqual(sum(key[1] == mode for key in index), n)
                for model in next(iter(release["suites"].values()))["models"]:
                    expected = {s["workgrade_id"]: s["models"][model][mode + "_score"]
                                for s in release["suites"].values()}
                    key = model, mode
                    if all(value is None for value in expected.values()):
                        self.assertNotIn(key, groups)
                    else:
                        self.assertEqual(groups[key], expected)
                        self.assertEqual(float(index[key]["score_out_of_100"]), sum(expected.values()) / 4)


if __name__ == "__main__":
    unittest.main()
