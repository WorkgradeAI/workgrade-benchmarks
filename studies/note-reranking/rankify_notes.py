"""Rank the four published notes without answers, or check saved first choices with Rankify."""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import tempfile
from copy import copy
from pathlib import Path

import score_notes as wg


def inputs(benchmark):
    """The input contains no answer, role, source order, score or relevance field."""
    wg.check_order(benchmark)
    for qid, question in sorted(benchmark.questions.items()):
        group = benchmark.accounts[question.account_index]
        yield {
            "query_id": qid,
            "question": question.text,
            "ctxs": [
                {"id": key, "text": text, "title": ""}
                for key, text in zip(group.candidate_ids, group.texts, strict=True)
            ],
        }


def _check(items, expected, qid, *, ordered):
    observed = [(item.id, item.text) for item in items]
    wanted = [(item["id"], item["text"]) for item in expected]
    if not ordered:
        if any(not isinstance(key, str) or not isinstance(text, str) for key, text in observed):
            raise wg.ScoreError(f"{qid}: a note ID or text is missing.")
        observed.sort()
        wanted.sort()
    if observed != wanted:
        raise wg.ScoreError(f"{qid}: expected exactly the four published note IDs and texts.")
    if any(c.has_answer is not None or c.title for c in items):
        raise wg.ScoreError(f"{qid}: unexpected relevance label or title.")


def documents(benchmark=None):
    """Return unlabelled Rankify Documents in the same order as the offline scorer."""
    from rankify.dataset.dataset import Dataset

    if benchmark is None:
        benchmark = wg.load_benchmark(wg.default_choices_path())
    rows = list(inputs(benchmark))
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "workgrade.json"
        path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
        docs = Dataset.load_dataset(str(path), n_docs=4)
    if len(docs) != len(rows):
        raise wg.ScoreError("Rankify did not load every question exactly once.")
    for doc, row in zip(docs, rows, strict=True):
        qid, text = row["query_id"], row["question"]
        if doc.id != qid or doc.question.question not in (text, text + "?"):
            raise wg.ScoreError(f"{qid}: unexpected question or ID after loading.")
        # Rankify may add '?' to a request. Preserve the strings used in the original test.
        doc.question.question = text
        if any(doc.answers.answers) or doc.reorder_contexts or any(c.score is not None for c in doc.contexts):
            raise wg.ScoreError(f"{qid}: expected unscored inputs without answers.")
        _check(doc.contexts, row["ctxs"], qid, ordered=True)
    return docs


def save_choices(docs, path):
    """Save one prediction per question after reranker.rank(docs). Never use input order as a fallback."""
    expected = {r["query_id"]: r for r in inputs(wg.load_benchmark(wg.default_choices_path()))}
    picks = {}
    for doc in docs:
        qid = doc.id
        row = expected.get(qid)
        if row is None or qid in picks or doc.question.question != row["question"] or any(doc.answers.answers):
            raise wg.ScoreError(f"{qid}: duplicate, changed or unknown question, or answer present.")
        if not doc.reorder_contexts:
            raise wg.ScoreError(f"{qid}: no ranking returned.")
        _check(doc.reorder_contexts, row["ctxs"], qid, ordered=False)
        picks[qid] = doc.reorder_contexts[0].id
    if picks.keys() != expected.keys():
        raise wg.ScoreError("Missing rankings. Return all 360 questions.")
    with Path(path).open("x", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["query_id", "note_id"])
        writer.writerows(sorted(picks.items()))


def replay(benchmark, docs, name, predictions):
    """Score only rank one. The saved choices say nothing about ranks two through four."""
    from rankify.metrics.retriever_metrics import RetrieverMetrics

    result = wg.score_column(benchmark, name, predictions)
    scored = []
    for doc in docs:
        winner = predictions[doc.id]
        chosen, = (copy(c) for c in doc.contexts if c.id == winner)
        chosen.has_answer = winner == benchmark.questions[doc.id].correct_note_id
        judged = copy(doc)
        judged.reorder_contexts = [chosen]
        scored.append(judged)
    percent = RetrieverMetrics(scored).top_k_accuracy(1, use_reordered=True)
    if not math.isclose(percent, 100 * result["overall"]["accuracy"], abs_tol=1e-10):
        raise wg.ScoreError(f"{name}: Rankify and the reference scorer disagree.")
    return {**result, "rankify_top_1_percent": percent}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="?", type=Path, help="Saved note IDs with a query_id column")
    parser.add_argument("--export", type=Path, help="Write a new Rankify JSON file without labels and exit")
    parser.add_argument("--column", help="Score a single prediction column. By default score them all.")
    args = parser.parse_args()
    if args.export and (args.csv or args.column):
        parser.error("Use --export by itself.")
    try:
        benchmark = wg.load_benchmark(wg.default_choices_path())
        if args.export:
            with args.export.open("x", encoding="utf-8") as output:
                json.dump(list(inputs(benchmark)), output, ensure_ascii=False, indent=2)
                output.write("\n")
            return 0
        path = args.csv or Path(__file__).with_name("first-choices.csv")
        columns = wg.load_predictions(path, benchmark, column=args.column, score_all=args.column is None)
        docs = documents(benchmark)
        print(json.dumps([replay(benchmark, docs, name, col) for name, col in columns.items()], indent=2))
    except ImportError as exc:
        parser.exit(2, f"Missing Rankify dependency ({exc}). See RANKIFY.md for setup.\n")
    except (wg.ScoreError, OSError) as exc:
        parser.exit(2, f"{exc}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
