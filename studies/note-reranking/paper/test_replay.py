"""Offline regression checks for malformed runs. Never modify the published files."""

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import audit
import contrasts
import replay
import sensitivity


class ReplayChecks(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name).resolve()
        self.p = self.root / "paper"
        self.p.mkdir()
        self.original = self.p / "recorded"
        self.other = self.p / "probe-recorded"
        self.dest = self.root / "output"
        self.dest.mkdir()
        self.id = "bge"
        self.data = self.original / self.id
        for source, dest in [("recorded", self.original), ("probe-recorded", self.other)]:
            shutil.copytree(audit.HERE / source / self.id, dest / self.id)
        self.path = self.data / "WorkgradeNoteReranking_predictions.json"
        self.receipt = self.data / "scores.json"

    def invalid(self, change, label):
        data = audit.read_json(self.path)
        change(data["default"]["test"])
        self.path.write_text(json.dumps(data), encoding="utf-8")
        # Deliberately update the inner checksum to exercise the semantic checks.
        rec = audit.read_json(self.receipt)
        rec["predictions_sha256"] = replay.digest(self.path)
        audit.put(self.receipt, rec)
        with self.assertRaisesRegex(ValueError, label):
            audit.analyze(self.original, self.dest, [self.id])

    def test_duplicate_json_key(self):
        self.path.write_text('{"same": 1, "same": 2}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            audit.read_json(self.path)

    def test_missing_request(self):
        self.invalid(lambda raw: raw.popitem(), "query set")

    def test_missing_candidate(self):
        self.invalid(lambda raw: next(iter(raw.values())).popitem(), "invalid scores")

    def test_nonfinite(self):
        self.invalid(lambda raw: self.set_score(raw, float("nan")), "invalid scores")

    def test_boolean_instead_of_number(self):
        self.invalid(lambda raw: self.set_score(raw, True), "invalid scores")

    @staticmethod
    def set_score(raw, score):
        scores = next(iter(raw.values()))
        scores[next(iter(scores))] = score

    def test_revision(self):
        score = audit.read_json(self.receipt)
        score["revision"] = "incorrect"
        audit.put(self.receipt, score)
        with self.assertRaisesRegex(ValueError, "identity"):
            audit.analyze(self.original, self.dest, [self.id])

    def test_probe_in_original(self):
        with self.assertRaisesRegex(ValueError, "query set"):
            audit.analyze(self.other, self.dest, [self.id])

    def test_original_in_probe(self):
        with self.assertRaisesRegex(ValueError, self.id):
            contrasts.analyze_pairs(self.original, self.original, self.dest, [self.id])

    def test_wrong_probe_label(self):
        path = self.other / self.id / "scores.json"
        meta = audit.read_json(path)
        meta["diagnostic"] = "wrong-test"
        audit.put(path, meta)
        with self.assertRaisesRegex(ValueError, self.id):
            contrasts.analyze_pairs(self.original, self.other, self.dest, [self.id])

    def test_sole_match(self):
        self.assertEqual(
            (1, 2), sensitivity.shortcut(["Note tags", "Previously open", "Uses blue", "Print now"])
        )

    def test_ambiguous_or_no_match(self):
        self.assertEqual(
            (2, 0), sensitivity.shortcut(["Use blue", "Uses red", "Runs nightly", "Pack"])
        )
        self.assertEqual(
            (0, 0), sensitivity.shortcut(["Note tags", "Wasn't open", "Use blue", "Print now"])
        )

    def test_hash_checks_cover_all_recorded_files(self):
        path = self.p / "files.sha256"
        path.write_text(replay.digest(self.receipt) + "  recorded/bge/scores.json\n")
        with (
            mock.patch.object(replay, "HERE", self.p),
            self.assertRaisesRegex(ValueError, "Missing checksum"),
        ):
            replay.integrity()

    def test_duplicate_file(self):
        entry = replay.digest(self.receipt) + "  recorded/bge/scores.json\n"
        (self.p / "files.sha256").write_text(entry * 2)
        with (
            mock.patch.object(replay, "HERE", self.p),
            self.assertRaisesRegex(ValueError, "recorded/bge/scores.json"),
        ):
            replay.integrity()

    def test_changed_file(self):
        (self.p / "files.sha256").write_text(
            hashlib.sha256(b"changed").hexdigest() + "  recorded/bge/scores.json\n"
        )
        with (
            mock.patch.object(replay, "HERE", self.p),
            self.assertRaisesRegex(ValueError, "Checksum mismatch"),
        ):
            replay.integrity()


if __name__ == "__main__":
    unittest.main()
