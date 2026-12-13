"""Export Workgrade Wave 1 as three analysis tables using the Python standard library."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[2]
CATALOG_SHA256 = "7bedaa7a4d309fc3545ec3c621228322f5e611e1893ea8a2b15fbc6a636d854b"


def table(path, rows):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def cases(suites):
    seen = set()
    for suite in suites:
        name = suite["workgrade_id"]
        path = ROOT / "suites-public" / (name + ".json")
        data = json.loads(path.read_bytes())
        if data["license"] != "CC-BY-4.0" or len(data["cases"]) != 18:
            raise ValueError("Unexpected development release")
        if data["workgrade_id"] != name or data["suite_id"] != suite["suite_id"]:
            raise ValueError("Suite identity mismatch")
        for case in data["cases"]:
            if case["case_id"] in seen:
                raise ValueError("Duplicate case")
            seen.add(case["case_id"])
            row = {"workgrade_id": name, "suite": suite["workgrade_name"]}
            for key, value in case.items():
                if isinstance(value, (list, dict)):
                    row[key + "_json"] = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
                else:
                    row[key] = value
            yield row


def consistent(records, key):
    values = [entry[key] for entry in records]
    if not all(value == values[0] for value in values):
        raise ValueError(f"Inconsistent {key} across suites")
    return values[0]


def export(dest):
    raw = (ROOT / "results" / "catalog.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != CATALOG_SHA256:
        raise ValueError("Expected the published Workgrade Wave 1 catalog")
    suites = sorted(json.loads(raw)["suites"].values(), key=lambda s: s["workgrade_id"])
    public = list(cases(suites))
    results, components = [], []
    for model in sorted(suites[0]["models"]):
        records = [s["models"][model] for s in suites]
        for condition, effort_key, date_key in (
            ("bare", "effort_tier", "verified_at"),
            ("equipped", "equipped_effort_tier", "equipped_verified_at"),
        ):
            scores = [r[condition + "_score"] for r in records]
            if all(score is None for score in scores):
                continue
            if not all(type(v) in (int, float) and 0 <= v <= 100 for v in scores):
                raise ValueError(f"Incomplete or invalid scores for {model}, {condition}")
            if any(r["source"] != "eval_live" or r["status"] != "measured" for r in records):
                raise ValueError("Expected measured results")
            common = {
                "model_id": model,
                "model": consistent(records, "display_name"),
                "condition": condition,
                "effort": consistent(records, effort_key),
                "verified_at_utc": consistent(records, date_key),
            }
            results.append({
                **common,
                "score_out_of_100": f"{mean(scores):.2f}",
                "scenarios": 12,
                "suites": len(suites),
            })
            for suite, score in zip(suites, scores, strict=True):
                components.append({
                    **common,
                    "workgrade_id": suite["workgrade_id"],
                    "suite": suite["workgrade_name"],
                    "score_out_of_100": score,
                    "scenarios": 3,
                })
    if (len(results), len(components), len(public)) != (23, 92, 72):
        raise ValueError("Unexpected release coverage")
    dest.mkdir(parents=True, exist_ok=False)
    table(dest / "scores.csv", results)
    table(dest / "suite_scores.csv", components)
    table(dest / "cases.csv", public)
    (dest / "LICENSE-DATASET.txt").write_bytes((ROOT / "LICENSE-DATASET").read_bytes())
    # The guide published with version 1 ends in a blank line.
    guide = Path(__file__).with_name("README.txt").read_text(encoding="utf-8")
    (dest / "README.txt").write_bytes((guide.rstrip() + "\n\n").encode("utf-8"))
    print("Exported 23 model settings, 92 suite scores and 72 open development cases.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="New output directory")
    export(parser.parse_args().folder)
