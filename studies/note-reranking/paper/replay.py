"""Verify the study's files and regenerate ranking tables in a temporary directory."""

from __future__ import annotations

import argparse
import csv
import hashlib
import tempfile
from pathlib import Path

from audit import HERE, analyze, check, read_json
from contrasts import analyze_pairs
from sensitivity import checks


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def integrity() -> None:
    entries = (HERE / "files.sha256").read_text().splitlines()
    checked = set()
    for line in entries:
        expected, name = line.split("  ", 1)
        path = (HERE / name).resolve()
        check(HERE in path.parents and path not in checked, name)
        check(digest(path) == expected, f"Checksum mismatch in {name}")
        checked.add(path)
    inputs = {
        p.resolve()
        for folder in ("recorded", "probe-recorded", "analysis", "weights")
        for p in (HERE / folder).rglob("*")
        if p.suffix in (".json", ".csv")
    }
    inputs.update(
        HERE / name for name in ("metadata.json", "targets.json", "concerns.csv", "inputs.json")
    )
    check(inputs <= checked, f"Missing checksum for {len(inputs - checked)} inputs")
    check(
        digest(HERE.parent / "choices.json")
        == "1ef111a6db354190e8693faaed4424e32d55ed97a64e0ff3a55897a69858357c",
        "Unexpected question file",
    )
    print(f"Verified {len(checked)} files and the question key.")


def verify_repeat() -> None:
    with (HERE / "analysis/second-pass.csv").open(encoding="utf-8") as f:
        second = list(csv.DictReader(f))
    ids = list(read_json(HERE / "targets.json"))
    check([row["system"] for row in second] == ids, "Second-run coverage")
    for row in second:
        k = row["system"]
        p = HERE / "recorded" / k / "WorkgradeNoteReranking_predictions.json"
        check(row["first_sha256"] == row["repeat_sha256"] == digest(p), k)
        check(
            all(
                float(row[field]) == 0
                for field in (
                    "score_changes",
                    "first_changed",
                    "rank_changed",
                    "maximum_abs_difference",
                    "delta_hit_rate_at_1",
                    "delta_ndcg_at_10",
                    "delta_map_at_10",
                )
            ),
            k,
        )
    print("The 11 repeat receipts match the saved prediction hashes.")


def replay(intervals: bool) -> None:
    integrity()
    verify_repeat()
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td)
        if intervals:
            from diagnostics import compute

            compute(HERE / "recorded", folder)
        else:
            analyze(HERE / "recorded", folder)
        analyze_pairs(HERE / "recorded", HERE / "probe-recorded", folder)
        checks(folder, intervals)
        files = sorted(folder.glob("*"))
        expected = {p.name for p in (HERE / "analysis").iterdir() if p.is_file()} - {
            "second-pass.csv"
        }
        if not intervals:
            expected -= {
                "by-area.csv",
                "paired-differences.csv",
                "intervals.csv",
                "settings.json",
                "overlap.csv",
                "sensitivity-intervals.json",
            }
        check({p.name for p in files} == expected, "Incomplete output tables")
        for p in files:
            check(p.read_bytes() == (HERE / "analysis" / p.name).read_bytes(), p.name)
        print(
            f"Reproduced {len(files)} tables. Checked 31,680 note scores in two separate experiments."
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--intervals",
        action="store_true",
        help="Recompute descriptive intervals with NumPy.",
    )
    replay(parser.parse_args().intervals)
