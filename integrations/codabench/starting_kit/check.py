"""Check only the five named text files, then prepare a data-only ZIP."""

import argparse
import json
from pathlib import Path
import zipfile

from scoring import CONDITIONS, evaluate, replies, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Folder containing the five reply files")
    parser.add_argument("output", type=Path, help="New folder for the report and the ZIP")
    args = parser.parse_args()
    answers = replies(args.folder)
    keys = json.loads(Path(__file__).with_name("expected.json").read_text(encoding="utf-8"))
    counts, details = evaluate(answers, keys)
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "report.html").write_text(report(counts, details), encoding="utf-8")
    (args.output / "scores.json").write_text(
        json.dumps(counts, indent=2) + "\n", encoding="utf-8"
    )
    with zipfile.ZipFile(args.output / "submission.zip", "x", zipfile.ZIP_DEFLATED) as z:
        for c in CONDITIONS:
            z.writestr(c + ".txt", answers[c].encode("utf-8"))
    print(f"{counts['correct']}/75 correct. Review {args.output / 'report.html'}.")
    print("Nothing was uploaded.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
