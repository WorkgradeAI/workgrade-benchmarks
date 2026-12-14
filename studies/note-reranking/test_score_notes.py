"""Offline unit and CLI tests for score_notes.py against published data."""

from __future__ import annotations

import copy
import csv
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import score_notes

ROOT = Path(__file__).resolve().parent
CHOICES_PATH = ROOT / "choices.json"
FIRST_CHOICES_PATH = ROOT / "first-choices.csv"
SCRIPT_PATH = ROOT / "score_notes.py"


def run_cli(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT_PATH), *args],
        cwd=str(cwd or ROOT),
        text=True,
        capture_output=True,
        check=False,
    )


class TestPublishedData(unittest.TestCase):
    """Verify exact counts against published choices.json and first-choices.csv."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.raw_choices = json.loads(CHOICES_PATH.read_text(encoding="utf-8"))
        cls.benchmark = score_notes.load_benchmark(CHOICES_PATH)

    def test_all_three_published_methods_match_choices_json(self) -> None:
        proc = run_cli(str(FIRST_CHOICES_PATH), "--all", "--json")
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertEqual(proc.stderr, "")

        payload = json.loads(proc.stdout)
        results = payload["results"]
        models = self.raw_choices["models"]
        roles = self.raw_choices["roles"]
        self.assertEqual([r["column"] for r in results], models)

        for idx, res in enumerate(results):
            expected_role_hits = self.raw_choices["results"][idx]
            actual_role_hits = [res["by_type"][role]["correct"] for role in roles]
            self.assertEqual(actual_role_hits, expected_role_hits)
            self.assertEqual(res["overall"]["correct"], sum(expected_role_hits))
            self.assertEqual(res["overall"]["total"], 360)
            self.assertEqual(res["accounts_all_correct"]["total"], 90)

        minilm, random_enc, no_rerank = results
        self.assertEqual(minilm["overall"]["correct"], 298)
        self.assertEqual(minilm["accounts_all_correct"]["count"], self.raw_choices["all_four"])
        self.assertEqual(
            minilm["previous_on_current"]["count"], self.raw_choices["current_first"]["previous"]
        )
        self.assertEqual(
            minilm["current_question_picks"],
            {"current": 40, "previous": 46, "related": 4, "administrative": 0},
        )

        self.assertEqual(random_enc["overall"]["correct"], 90)
        self.assertEqual(random_enc["previous_on_current"]["count"], 23)
        self.assertEqual(random_enc["accounts_all_correct"]["count"], 0)

        self.assertEqual(no_rerank["overall"]["correct"], 90)
        self.assertEqual(no_rerank["previous_on_current"]["count"], 20)
        self.assertEqual(no_rerank["accounts_all_correct"]["count"], 0)
        self.assertEqual(
            no_rerank["current_previous_pairs"],
            {
                "total": 90,
                "same_note": 90,
                "previous_twice": 20,
                "both_correct": 0,
            },
        )

    def test_human_readable_output_and_single_column_flag(self) -> None:
        proc = run_cli(str(FIRST_CHOICES_PATH), "--column", "all-MiniLM-L6-v2")
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn("Overall: 298 / 360 (82.8%)", proc.stdout)
        self.assertIn("current: 40 / 90 (44.4%)", proc.stdout)
        self.assertIn("previous: 79 / 90 (87.8%)", proc.stdout)
        self.assertIn("related: 90 / 90 (100.0%)", proc.stdout)
        self.assertIn("administrative: 89 / 90 (98.9%)", proc.stdout)
        self.assertIn("Previous selected on current questions: 46 / 90 (51.1%)", proc.stdout)
        self.assertIn("Accounts with all four correct: 32 / 90 (35.6%)", proc.stdout)


class TestOrderIndependence(unittest.TestCase):
    """Ensure scores do not depend on CSV row/column order or choices.json ordering."""

    def test_shuffled_csv_rows_and_reordered_columns(self) -> None:
        with FIRST_CHOICES_PATH.open("r", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        rng = random.Random(42)
        rng.shuffle(rows)

        with tempfile.TemporaryDirectory() as tmp:
            reordered_csv = Path(tmp) / "reordered.csv"
            with reordered_csv.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.writer(handle, lineterminator="\n")
                # Extra unrelated column and query_id placed last.
                writer.writerow(["extra_note", "minilm_copy", "query_id"])
                for idx, row in enumerate(rows):
                    writer.writerow([f"meta-{idx}", row["all-MiniLM-L6-v2"], row["query_id"]])

            proc = run_cli(str(reordered_csv), "--column", "minilm_copy", "--json")
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            res = json.loads(proc.stdout)
            self.assertEqual(res["overall"]["correct"], 298)
            self.assertEqual(res["by_type"]["current"]["correct"], 40)
            self.assertEqual(res["previous_on_current"]["count"], 46)
            self.assertEqual(res["accounts_all_correct"]["count"], 32)

    def test_permuted_choices_json_accounts_candidates_and_roles(self) -> None:
        raw = json.loads(CHOICES_PATH.read_text(encoding="utf-8"))
        rng = random.Random(7)

        # Reverse top-level roles and shuffle accounts, candidate order, and explicit question roles.
        permuted = copy.deepcopy(raw)
        orig_roles = list(permuted["roles"])
        permuted["roles"] = list(reversed(orig_roles))
        rng.shuffle(permuted["accounts"])

        for acc in permuted["accounts"]:
            old_ids = list(acc["ids"])
            old_notes = list(acc["notes"])
            perm = list(range(len(old_ids)))
            rng.shuffle(perm)
            inv = {old_idx: new_idx for new_idx, old_idx in enumerate(perm)}
            acc["ids"] = [old_ids[i] for i in perm]
            acc["notes"] = [old_notes[i] for i in perm]

            tagged_questions = []
            for role, q in zip(orig_roles, acc["questions"]):
                q_copy = dict(q)
                q_copy["key"] = inv[q["key"]]
                q_copy["role"] = role
                tagged_questions.append(q_copy)
            rng.shuffle(tagged_questions)
            acc["questions"] = tagged_questions

        with tempfile.TemporaryDirectory() as tmp:
            permuted_path = Path(tmp) / "permuted-choices.json"
            permuted_path.write_text(json.dumps(permuted), encoding="utf-8")

            proc = run_cli(
                str(FIRST_CHOICES_PATH),
                "--choices",
                str(permuted_path),
                "--column",
                "all-MiniLM-L6-v2",
                "--json",
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            res = json.loads(proc.stdout)
            self.assertEqual(res["overall"]["correct"], 298)
            self.assertEqual(res["by_type"]["current"]["correct"], 40)
            self.assertEqual(res["by_type"]["previous"]["correct"], 79)
            self.assertEqual(res["by_type"]["related"]["correct"], 90)
            self.assertEqual(res["by_type"]["administrative"]["correct"], 89)
            self.assertEqual(res["previous_on_current"]["count"], 46)
            self.assertEqual(res["accounts_all_correct"]["count"], 32)

    def test_reversed_roles_without_explicit_role_field_and_bom_crlf(self) -> None:
        raw = json.loads(CHOICES_PATH.read_text(encoding="utf-8"))
        reversed_choices = copy.deepcopy(raw)
        reversed_choices["roles"] = list(reversed(reversed_choices["roles"]))
        for acc in reversed_choices["accounts"]:
            acc["questions"] = list(reversed(acc["questions"]))

        with tempfile.TemporaryDirectory() as tmp:
            rev_path = Path(tmp) / "reversed-choices.json"
            rev_path.write_text(json.dumps(reversed_choices), encoding="utf-8")

            # Write predictions with UTF-8 BOM and CRLF endings, and run from tmp cwd.
            bom_csv = Path(tmp) / "bom-crlf.csv"
            with FIRST_CHOICES_PATH.open("r", encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            lines = ["query_id,minilm"] + [f"{r['query_id']},{r['all-MiniLM-L6-v2']}" for r in rows]
            bom_csv.write_bytes(("\r\n".join(lines) + "\r\n").encode("utf-8-sig"))

            proc = run_cli(str(bom_csv), "--choices", str(rev_path), "--json", cwd=Path(tmp))
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            res = json.loads(proc.stdout)
            self.assertEqual(res["overall"]["correct"], 298)
            self.assertEqual(res["by_type"]["current"]["correct"], 40)
            self.assertEqual(res["previous_on_current"]["count"], 46)
            self.assertEqual(res["accounts_all_correct"]["count"], 32)

            # Running from another directory without --choices finds choices.json next to score_notes.py.
            proc_default = run_cli(str(bom_csv), "--json", cwd=Path(tmp))
            self.assertEqual(proc_default.returncode, 0, msg=proc_default.stderr)
            self.assertEqual(json.loads(proc_default.stdout)["overall"]["correct"], 298)


class TestSampleGenerationAndOneColumnScoring(unittest.TestCase):
    """Test valid one-column sample generation and auto-detected single-column scoring."""

    def test_write_sample_and_score_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sample_path = Path(tmp) / "sample.csv"
            gen = run_cli("--write-sample", str(sample_path), "--column", "my_lab_model")
            self.assertEqual(gen.returncode, 0, msg=gen.stderr)
            self.assertIn("360", gen.stdout)

            with sample_path.open("r", encoding="utf-8", newline="") as handle:
                rows = list(csv.reader(handle))
            self.assertEqual(rows[0], ["query_id", "my_lab_model"])
            self.assertEqual(len(rows), 361)

            # Single prediction column works both with and without --column.
            scored_auto = run_cli(str(sample_path), "--json")
            self.assertEqual(scored_auto.returncode, 0, msg=scored_auto.stderr)
            res = json.loads(scored_auto.stdout)
            self.assertEqual(res["column"], "my_lab_model")
            self.assertEqual(res["overall"]["correct"], 90)
            self.assertEqual(res["by_type"]["current"]["correct"], 26)
            self.assertEqual(res["by_type"]["previous"]["correct"], 20)
            self.assertEqual(res["by_type"]["related"]["correct"], 19)
            self.assertEqual(res["by_type"]["administrative"]["correct"], 25)
            self.assertEqual(res["previous_on_current"]["count"], 20)
            self.assertEqual(res["accounts_all_correct"]["count"], 0)

    def test_write_sample_to_stdout_default_column(self) -> None:
        proc = run_cli("--write-sample", "-")
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        lines = proc.stdout.splitlines()
        self.assertEqual(lines[0], "query_id,note_id")
        self.assertEqual(len(lines), 361)

    def test_perfect_oracle_one_column_csv(self) -> None:
        benchmark = score_notes.load_benchmark(CHOICES_PATH)
        with tempfile.TemporaryDirectory() as tmp:
            oracle_path = Path(tmp) / "oracle.csv"
            with oracle_path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.writer(handle, lineterminator="\n")
                writer.writerow(["query_id", "oracle"])
                for qid, question in benchmark.questions.items():
                    writer.writerow([qid, question.correct_note_id])

            proc = run_cli(str(oracle_path), "--json")
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            res = json.loads(proc.stdout)
            self.assertEqual(res["overall"]["correct"], 360)
            self.assertEqual(res["previous_on_current"]["count"], 0)
            self.assertEqual(res["accounts_all_correct"]["count"], 90)
            self.assertEqual(
                res["current_previous_pairs"],
                {
                    "total": 90,
                    "same_note": 0,
                    "previous_twice": 0,
                    "both_correct": 90,
                },
            )


class TestValidationDiagnostics(unittest.TestCase):
    """Ensure invalid or partial files fail loudly with no score printed."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.benchmark = score_notes.load_benchmark(CHOICES_PATH)
        with FIRST_CHOICES_PATH.open("r", encoding="utf-8", newline="") as handle:
            cls.valid_rows = [
                (row["query_id"], row["all-MiniLM-L6-v2"]) for row in csv.DictReader(handle)
            ]

    def _write_csv(self, tmp: str, name: str, header: list[str], rows: list[list[str]]) -> Path:
        path = Path(tmp) / name
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(header)
            writer.writerows(rows)
        return path

    def test_partial_file_missing_query_ids(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            partial = self._write_csv(
                tmp, "partial.csv", ["query_id", "pred"], [list(r) for r in self.valid_rows[:-2]]
            )
            proc = run_cli(str(partial), "--column", "pred")
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(proc.stdout, "")
            self.assertIn("Missing 2 of 360 query_id(s)", proc.stderr)
            self.assertIn("no score computed", proc.stderr)

    def test_duplicate_query_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rows = [list(r) for r in self.valid_rows]
            rows.append(list(self.valid_rows[0]))
            dup_csv = self._write_csv(tmp, "dup.csv", ["query_id", "pred"], rows)
            proc = run_cli(str(dup_csv), "--column", "pred")
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(proc.stdout, "")
            self.assertIn("Duplicate query_id(s)", proc.stderr)
            self.assertIn(self.valid_rows[0][0], proc.stderr)

    def test_missing_blank_candidate_value(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rows = [list(r) for r in self.valid_rows]
            rows[3][1] = ""
            blank_csv = self._write_csv(tmp, "blank.csv", ["query_id", "pred"], rows)
            proc = run_cli(str(blank_csv), "--column", "pred")
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(proc.stdout, "")
            self.assertIn("missing/blank candidate(s)", proc.stderr)
            self.assertIn(rows[3][0], proc.stderr)

    def test_foreign_candidate_from_another_account(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rows = [list(r) for r in self.valid_rows]
            qid = rows[0][0]
            acct_idx = self.benchmark.questions[qid].account_index
            other_acct = self.benchmark.accounts[(acct_idx + 1) % len(self.benchmark.accounts)]
            foreign_note_id = other_acct.candidate_ids[0]
            rows[0][1] = foreign_note_id

            foreign_csv = self._write_csv(tmp, "foreign-account.csv", ["query_id", "pred"], rows)
            proc = run_cli(str(foreign_csv), "--column", "pred")
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(proc.stdout, "")
            self.assertIn("foreign candidate(s) from another account", proc.stderr)
            self.assertIn(foreign_note_id, proc.stderr)

    def test_foreign_unknown_candidate_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rows = [list(r) for r in self.valid_rows]
            rows[1][1] = "not-a-valid-note-id"
            unknown_csv = self._write_csv(tmp, "unknown-cand.csv", ["query_id", "pred"], rows)
            proc = run_cli(str(unknown_csv), "--column", "pred")
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(proc.stdout, "")
            self.assertIn("unknown/foreign candidate(s)", proc.stderr)
            self.assertIn("not-a-valid-note-id", proc.stderr)

    def test_unknown_query_id_and_combined_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rows = [list(r) for r in self.valid_rows[:-1]]
            rows.append(["foreign-query-id", "bogus-note"])
            bad_csv = self._write_csv(tmp, "bad.csv", ["query_id", "pred"], rows)
            proc = run_cli(str(bad_csv), "--column", "pred")
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(proc.stdout, "")
            self.assertIn("Missing 1 of 360 query_id(s)", proc.stderr)
            self.assertIn("Unknown/foreign query_id(s)", proc.stderr)

    def test_header_and_column_selection_errors(self) -> None:
        # Multi-column CSV without --column or --all must ask the user to choose.
        multi = run_cli(str(FIRST_CHOICES_PATH))
        self.assertNotEqual(multi.returncode, 0)
        self.assertEqual(multi.stdout, "")
        self.assertIn("Multiple prediction columns found", multi.stderr)
        self.assertIn("--column", multi.stderr)

        # Unknown --column lists available columns.
        bad_col = run_cli(str(FIRST_CHOICES_PATH), "--column", "does-not-exist")
        self.assertNotEqual(bad_col.returncode, 0)
        self.assertEqual(bad_col.stdout, "")
        self.assertIn("not found", bad_col.stderr)
        self.assertIn("all-MiniLM-L6-v2", bad_col.stderr)

        with tempfile.TemporaryDirectory() as tmp:
            dup_hdr = self._write_csv(tmp, "dup-hdr.csv", ["query_id", "m", "m"], [["q", "a", "b"]])
            proc = run_cli(str(dup_hdr), "--column", "m")
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("duplicate column name", proc.stderr)

            no_qid = self._write_csv(tmp, "no-qid.csv", ["id", "m"], [["q", "a"]])
            proc2 = run_cli(str(no_qid), "--column", "m")
            self.assertNotEqual(proc2.returncode, 0)
            self.assertIn("missing required 'query_id' column", proc2.stderr)

    def test_malformed_row_and_invalid_choices_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_row = Path(tmp) / "short-row.csv"
            bad_row.write_text("query_id,pred\nonly_one_cell\n", encoding="utf-8")
            proc = run_cli(str(bad_row))
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(proc.stdout, "")
            self.assertIn("Malformed CSV row(s)", proc.stderr)

            # Duplicate candidate IDs in choices.json.
            bad_choices = json.loads(CHOICES_PATH.read_text(encoding="utf-8"))
            bad_choices["accounts"][0]["ids"][1] = bad_choices["accounts"][0]["ids"][0]
            bad_choices_path = Path(tmp) / "bad-choices.json"
            bad_choices_path.write_text(json.dumps(bad_choices), encoding="utf-8")
            proc2 = run_cli(
                str(FIRST_CHOICES_PATH),
                "--choices",
                str(bad_choices_path),
                "--column",
                "all-MiniLM-L6-v2",
            )
            self.assertNotEqual(proc2.returncode, 0)
            self.assertEqual(proc2.stdout, "")
            self.assertIn("duplicate candidate note IDs", proc2.stderr)

    def test_all_columns_fails_without_partial_score_if_one_column_invalid(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rows = [[qid, nid, nid] for qid, nid in self.valid_rows]
            rows[5][2] = "bogus-note-id"
            mixed_csv = self._write_csv(tmp, "mixed.csv", ["query_id", "good_col", "bad_col"], rows)

            # Scoring only the valid column succeeds.
            ok = run_cli(str(mixed_csv), "--column", "good_col", "--json")
            self.assertEqual(ok.returncode, 0, msg=ok.stderr)
            self.assertEqual(json.loads(ok.stdout)["overall"]["correct"], 298)

            # Scoring --all must reject the file with zero stdout.
            fail = run_cli(str(mixed_csv), "--all")
            self.assertNotEqual(fail.returncode, 0)
            self.assertEqual(fail.stdout, "")
            self.assertIn("bad_col", fail.stderr)
            self.assertIn("no score computed", fail.stderr)


class TestReleaseAndModelInputs(unittest.TestCase):
    def setUp(self):
        self.raw = json.loads(CHOICES_PATH.read_text(encoding="utf-8"))
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.path = Path(self.temporary.name)

    def invalid_key(self, message):
        choices = self.path / "altered.json"
        choices.write_text(json.dumps(self.raw), encoding="utf-8")
        proc = run_cli("--choices", str(choices), "--write-inputs", "-")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn(message, proc.stderr)
        self.assertEqual(proc.stdout, "")

    def test_rejects_partial_benchmark_even_if_whole_group_dropped(self):
        self.raw["accounts"].pop()
        self.invalid_key("exactly 90 accounts")

    def test_rejects_swapped_keys_even_when_each_note_is_correct_once(self):
        a, b = self.raw["accounts"][12]["questions"][0:2]
        a["key"], b["key"] = b["key"], a["key"]
        self.invalid_key("published key")

    def test_rejects_changed_note_or_query_text(self):
        account = self.raw["accounts"][22]
        account["notes"][0] += "!"
        self.invalid_key("note text does not match")
        account["notes"][0] = account["notes"][0][:-1]
        account["questions"][3]["text"] += "!"
        self.invalid_key("question text does not match")

    def test_rejects_a_different_candidate_order_for_letters(self):
        account = self.raw["accounts"][5]
        account["ids"].reverse()
        account["notes"].reverse()
        for item in account["questions"]:
            item["key"] = 3 - item["key"]
        self.invalid_key("Option order differs")
        by_id = run_cli(str(FIRST_CHOICES_PATH), "--all", "--choices", str(self.path / "altered.json"))
        self.assertEqual(by_id.returncode, 0, by_id.stderr)
        self.assertIn("298 / 360", by_id.stdout)

    def test_blind_jsonl_has_only_request_and_candidates_in_published_order(self):
        result = run_cli("--write-inputs", "-")
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(len(lines), 360)
        expected = {
            q["id"]: (q["text"], list(zip(a["ids"], a["notes"])))
            for a in self.raw["accounts"]
            for q in a["questions"]
        }
        self.assertEqual([line["query_id"] for line in lines], sorted(expected))
        for row in lines:
            self.assertEqual(set(row), {"request", "query_id", "candidates"})
            request, choices = expected[row["query_id"]]
            self.assertEqual(row["request"], request)
            self.assertEqual(row["candidates"], [{"note_id": n, "text": t} for n, t in choices])

    def test_export_does_not_replace_existing_model_output(self):
        target = self.path / "existing.csv"
        target.write_bytes(b"existing results")
        for flag in ("--write-inputs", "--write-sample"):
            result = run_cli(flag, str(target))
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(target.read_bytes(), b"existing results")
            self.assertIn("Could not write", result.stderr)

    def test_unclosed_quote_is_rejected(self):
        malformed = self.path / "bad.csv"
        malformed.write_text('query_id,choice\n"unclosed,B', encoding="utf-8")
        proc = run_cli(str(malformed), "--letters")
        self.assertIn("Invalid CSV", proc.stderr)
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout, "")

    def test_letters_match_published_minilm_predictions(self):
        letters = self.path / "letters.csv"
        with letters.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(["query_id", "mine"])
            for a in self.raw["accounts"]:
                for q in a["questions"]:
                    writer.writerow([q["id"], "ABCD"[q["picks"][0]]])
        proc = run_cli(str(letters), "--letters", "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        scored = json.loads(proc.stdout)
        self.assertEqual(scored["overall"]["correct"], 298)
        self.assertEqual(scored["by_type"]["current"]["correct"], 40)
        self.assertEqual(scored["previous_on_current"]["count"], 46)
        self.assertEqual(
            scored["current_previous_pairs"],
            {
                "total": 90,
                "same_note": 49,
                "previous_twice": 42,
                "both_correct": 33,
            },
        )

    def test_letter_sample_and_wrong_letters(self):
        path = self.path / "sample.csv"
        proc = run_cli("--letters", "--write-sample", str(path))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        scored = run_cli(str(path), "--letters", "--json")
        self.assertEqual(json.loads(scored.stdout)["overall"]["correct"], 90)
        for bad in ("A.", "AC", "5", "B "):
            wrong = self.path / "wrong.csv"
            wrong.write_text(
                path.read_text(encoding="utf-8").replace(",A", "," + bad, 1), encoding="utf-8"
            )
            result = run_cli(str(wrong), "--letters")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("expected A-D", result.stderr)
            self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
