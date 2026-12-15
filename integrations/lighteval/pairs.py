"""Score each question type and both time periods in one LightEval details file."""

import argparse
import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pyarrow.parquet as pq

STUDY = Path(__file__).resolve().parents[2] / "studies" / "note-reranking"
DIGEST = "1ef111a6db354190e8693faaed4424e32d55ed97a64e0ff3a55897a69858357c"


@dataclass
class Result:
    correct: int
    both: int
    ties: int
    by_role: dict[str, int]


def reference():
    source = (STUDY / "choices.json").read_bytes()
    if hashlib.sha256(source).hexdigest() != DIGEST:
        raise ValueError("Use the original 360-question reference file.")
    dataset = json.loads(source)
    questions, pairs = {}, []
    for account in dataset["accounts"]:
        ids = account["ids"]
        notes = account["notes"]
        by_role = {}
        for role, question in zip(dataset["roles"], account["questions"], strict=True):
            by_role[role] = question["id"]
            questions[question["id"]] = (ids, notes, role, question)
        pairs.append((by_role["current"], by_role["previous"]))
    return questions, pairs


def summarize(rows, questions, pairs):
    hits, ties = {}, 0
    by_role = Counter()
    for row in rows:
        doc, metric = row["doc"], row["metric"]
        qid = doc["specific"]["query_id"]
        if qid not in questions or qid in hits:
            raise ValueError("Unknown or repeated question.")
        ids, notes, role, question = questions[qid]
        text = [
            "Which customer note best answers the request? Choose A, B, C or D.",
            "",
            "Request: " + question["text"],
            "",
            *[f"{letter}. {note}" for letter, note in zip("ABCD", notes, strict=True)],
            "",
            "Answer:",
        ]
        if (
            doc["query"] != "\n".join(text)
            or doc["task_name"] != "workgrade_notes|0"
            or doc["fewshot_samples"]
            or doc["choices"] != [" A", " B", " C", " D"]
            or doc["gold_index"] != question["key"]
            or doc["specific"]["tie_order"] != sorted(range(4), key=lambda i: ids[i], reverse=True)
        ):
            raise ValueError(f"Unexpected zero-shot task or candidate order for {qid}.")
        if metric["acc"] not in (0, 1) or metric["top_tie_rate"] not in (0, 1):
            raise ValueError("Expected binary results for each question.")
        hits[qid] = int(metric["acc"])
        by_role[role] += hits[qid]
        ties += int(metric["top_tie_rate"])
    if len(hits) != 360 or len(pairs) != 90:
        raise ValueError("Use the details from one complete 360-question evaluation.")
    both = sum(hits[current] and hits[old] for current, old in pairs)
    return Result(sum(hits.values()), both, ties, dict(by_role))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "details", type=Path, help="One Workgrade details file or a folder containing exactly one run."
    )
    args = parser.parse_args()
    path = args.details
    if path.is_dir():
        files = sorted(path.rglob("details_workgrade_notes*.parquet"))
        if len(files) != 1:
            parser.error(
                f"Found {len(files)} matching files. Pass the path to a single Workgrade details file."
            )
        path = files[0]
    rows = pq.read_table(path, columns=["doc", "metric"]).to_pylist()
    result = summarize(rows, *reference())
    print(f"Correct first choices: {result.correct}/360")
    for role in ("current", "previous", "related", "administrative"):
        print(f"  {role.capitalize()}: {result.by_role[role]}/90")
    print(f"Correct on both current and earlier requests: {result.both}/90 accounts")
    print(f"Tied for first: {result.ties}/360")


if __name__ == "__main__":
    main()
