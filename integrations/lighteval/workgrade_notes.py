"""
name:
Workgrade Customer Note Reranking

dataset:
Cryptojim/workgrade-note-reranking

abstract:
Given four customer notes, choose the one that answers a request.
Each of 90 fictional accounts has four questions. Each note is right once.
The model scores four letter choices with zero examples.

languages:
english

tags:
multiple-choice, synthetic, customer service

paper:
https://workgrade.org/reports/paired-reranking/
"""

from functools import cache
from math import isfinite

import numpy as np
from datasets import load_dataset
from lighteval.metrics.metrics_sample import SampleLevelComputation
from lighteval.metrics.utils.metric_utils import SampleLevelMetric, SamplingMethod
from lighteval.tasks.lighteval_task import LightevalTaskConfig
from lighteval.tasks.requests import Doc

REPO = "Cryptojim/workgrade-note-reranking"
REVISION = "3ef1e13efd08fc08981eaeb9c94b4040ee4bc5fa"
LETTERS = "ABCD"


def _index(config, key, value):
    rows = load_dataset(REPO, config, revision=REVISION, split="test")
    if config == "qrels" and any(row["score"] != 1 for row in rows):
        raise ValueError("Each question needs exactly one relevant note.")
    items = {row[key]: row[value] for row in rows}
    if len(rows) != 360 or len(items) != len(rows):
        raise ValueError(f"Expected 360 unique keys in {config}.")
    return items


@cache
def _tables():
    return (
        _index("queries", "id", "text"),
        _index("corpus", "id", "text"),
        _index("qrels", "query-id", "corpus-id"),
    )


def prompt(line, task_name="workgrade_notes"):
    if line.get("__few_shots"):
        raise ValueError(
            "Use workgrade_notes|0. The only available examples are test questions, "
            "so a worked example could reveal the answer."
        )
    questions, notes, answers = _tables()
    qid = line["query-id"]
    ids = line["corpus-ids"]
    if len(ids) != 4 or len(set(ids)) != 4 or answers[qid] not in ids:
        raise ValueError("Expected four distinct notes including the reference.")

    # Keep the published order. The model only sees one question and four notes.
    options = "\n".join(f"{letter}. {notes[key]}" for letter, key in zip(LETTERS, ids, strict=True))
    text = (
        "Which customer note best answers the request? Choose A, B, C or D.\n\n"
        f"Request: {questions[qid]}\n\n{options}\n\nAnswer:"
    )
    return Doc(
        task_name=task_name,
        query=text,
        choices=[f" {letter}" for letter in LETTERS],
        gold_index=ids.index(answers[qid]),
        specific={
            "query_id": qid,
            "tie_order": sorted(range(4), key=ids.__getitem__, reverse=True),
        },
    )


def first_choice(scores, order):
    """Return the best choice and whether it tied, following the report's TREC convention."""
    if len(scores) != 4 or any(isinstance(x, (bool, np.bool_)) or not isfinite(x) for x in scores):
        raise ValueError("A complete result needs four finite choice scores.")
    if sorted(order) != list(range(4)):
        raise ValueError("Invalid tie order.")
    # max keeps the first occurrence. The order here is descending document ID.
    winner = max(order, key=scores.__getitem__)
    tied = sum(x == scores[winner] for x in scores) > 1
    return winner, tied


class CorrectNote(SampleLevelComputation):
    """Did the highest scoring letter identify the reference note?"""

    def compute(self, doc, model_response, **kwargs):
        winner, _ = first_choice(model_response.logprobs, doc.specific["tie_order"])
        return int(winner == doc.gold_index)


class TiedNotes(SampleLevelComputation):
    """Did more than one letter share the highest score?"""

    def compute(self, doc, model_response, **kwargs):
        _, tied = first_choice(model_response.logprobs, doc.specific["tie_order"])
        return int(tied)


# LightEval 0.13 looks up each metric by name when metric_options is set.
accuracy = SampleLevelMetric(
    metric_name="acc",
    sample_level_fn=CorrectNote(),
    category=SamplingMethod.LOGPROBS,
    corpus_level_fn=np.mean,
    higher_is_better=True,
)
ties = SampleLevelMetric(
    metric_name="top_tie_rate",
    sample_level_fn=TiedNotes(),
    category=SamplingMethod.LOGPROBS,
    corpus_level_fn=np.mean,
    higher_is_better=False,
)


TASKS_TABLE = [
    LightevalTaskConfig(
        name="workgrade_notes",
        prompt_function=prompt,
        hf_repo=REPO,
        hf_subset="top_ranked",
        hf_revision=REVISION,
        hf_avail_splits=["test"],
        evaluation_splits=["test"],
        num_fewshots=0,
        metrics=[accuracy, ties],
        version=2,
    )
]
