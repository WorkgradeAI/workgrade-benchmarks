"""Replay the saved selections with the actual LightEval task, without running a model."""

import csv
import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from lighteval.metrics.metrics import Metrics
from lighteval.models.model_output import ModelResponse
from lighteval.tasks.registry import Registry
from pairs import STUDY, reference, summarize
from workgrade_notes import first_choice

HERE = Path(__file__).resolve().parent
PAPER = STUDY / "paper"


def records(name):
    with (PAPER / "analysis" / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def main():
    if not __debug__:
        raise RuntimeError("Run the check with Python assertions enabled.")
    questions, pairs = reference()
    name = "workgrade_notes|0"
    tasks = Registry(tasks=name, custom_tasks=str(HERE / "workgrade_notes.py")).load_tasks()
    task = tasks[name]
    docs = task.get_docs()
    assert len(docs) == 360
    assert Counter(d.gold_index for d in docs) == {0: 90, 1: 90, 2: 90, 3: 90}
    assert {d.specific["query_id"] for d in docs} == set(questions)
    totals = records("scores.csv")
    selections = {(r["system"], r["query_id"]): r for r in records("predictions.csv")}
    assert len(totals) == 11 and len(selections) == 3960
    (metric,) = task.metrics
    for row in totals:
        system = row["system"]
        file = PAPER / "recorded" / system / "WorkgradeNoteReranking_predictions.json"
        predictions = json.loads(file.read_text(encoding="utf-8"))["default"]["test"]
        assert predictions.keys() == questions.keys()
        hits, ties, first_position, details = [], [], [], []
        for doc in docs:
            qid = doc.specific["query_id"]
            ids = questions[qid][0]
            assert set(predictions[qid]) == set(ids)
            # Only the order and exact ties matter. These are saved ranking scores,
            # not probabilities from a new language model run.
            scores = [predictions[qid][key] for key in ids]
            choice, tied = first_choice(scores, doc.specific["tie_order"])
            ref = selections[system, qid]
            assert ids[choice] == ref["picked"] and ids[doc.gold_index] == ref["answer"]
            response = ModelResponse(logprobs=scores)
            scored = metric.compute_sample(doc=doc, model_response=response)
            assert scored["acc"] == int(ref["first_correct"])
            assert scored["top_tie_rate"] == tied == (int(ref["top_ties"]) > 1)
            details.append({"doc": asdict(doc), "metric": scored})
            hits.append(scored["acc"])
            ties.append(scored["top_tie_rate"])
            first_position.append(
                Metrics.loglikelihood_acc.value.compute_sample(doc=doc, model_response=response)["acc"]
            )
        total, both, tied_count = summarize(details, questions, pairs)
        assert total == sum(hits) == int(row["hits"])
        assert both == int(row["both"]) and tied_count == sum(ties)
        assert round(task.aggregation()["acc"](hits) * len(hits)) == sum(hits)
        assert round(task.aggregation()["top_tie_rate"](ties) * len(ties)) == sum(ties)
        if system == "bm25":
            assert (sum(hits), sum(first_position), sum(ties)) == (307, 306, 4)
        else:
            assert sum(ties) == 0 and first_position == hits
        print(f"{system:14}  {total:3}/360    {both:2}/90 pairs    {tied_count} tied at the top")
    print("All 3,960 saved first choices match. No new model was evaluated.")


if __name__ == "__main__":
    main()
