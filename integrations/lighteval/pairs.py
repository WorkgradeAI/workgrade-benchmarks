"""Summarize all questions and both time periods in one LightEval details file."""

import argparse
import hashlib
import json
from pathlib import Path

import pyarrow.parquet as pq

STUDY = Path(__file__).resolve().parents[2] / "studies" / "note-reranking"
DIGEST = "1ef111a6db354190e8693faaed4424e32d55ed97a64e0ff3a55897a69858357c"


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
            questions[question["id"]] = (ids, notes, question)
        pairs.append((by_role["current"], by_role["previous"]))
    return questions, pairs


def summarize(rows, questions, pairs):
    hits, ties = {}, 0
    for row in rows:
        doc, metric = row["doc"], row["metric"]
        qid = doc["specific"]["query_id"]
        if qid not in questions or qid in hits:
            raise ValueError("Unknown or repeated question.")
        ids, notes, question = questions[qid]
        text = [
            "Which customer note best answers the request? Choose A, B, C or D.",
            "",
            "Request: " + question["text"],
            "",
            *[f"{letter}. {note}" for letter, note in zip("ABCD", notes)],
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
        hits[qid] = metric["acc"]
        ties += metric["top_tie_rate"]
    if len(hits) != 360 or len(pairs) != 90:
        raise ValueError("Use the details from one complete 360-question evaluation.")
    both = sum(hits[current] and hits[old] for current, old in pairs)
    return sum(hits.values()), both, ties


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
    hits, both, ties = summarize(rows, *reference())
    print(f"Correct first choices: {hits}/360")
    print(f"Correct on both current and earlier requests: {both}/90 accounts")
    print(f"Tied for first: {ties}/360")


if __name__ == "__main__":
    main()
