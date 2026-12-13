"""Check the released lm-eval task against Workgrade's original answers.

Run `python integrations/lm-eval/check.py` from the repository root.
The first run downloads five public documents. No model credentials are needed.
"""

import hashlib
import json
from collections import Counter
from pathlib import Path

from lm_eval.evaluator import simple_evaluate
from lm_eval.models.dummy import DummyLM
from lm_eval.tasks import TaskManager
from utils import grade_orders

HERE = Path(__file__).resolve().parent
TASK = "workgrade_record_changes"
STUDY = HERE.parents[1] / "studies" / "record-changes" / "context-study.json"
DIGEST = "59074911d702286c33230977a3bf5c3c958a6ebc88eb5381af7c6aa88dc014ef"


def main():
    if not __debug__:
        raise RuntimeError("Use normal Python so the verification assertions run.")
    data = STUDY.read_bytes()
    assert hashlib.sha256(data).hexdigest() == DIGEST
    study = json.loads(data)
    manager = TaskManager(include_path=HERE, include_defaults=False)
    task = manager.load([TASK])["tasks"][TASK]
    docs = list(task.test_docs())
    index = {doc["prompt_sha256"]: doc for doc in docs}
    assert len(docs) == len(index) == 5 and set(index) == set(study["prompts"])
    for doc in docs:
        prompt = task.doc_to_text(doc)
        key = task.doc_to_target(doc)
        assert hashlib.sha256(prompt.encode()).hexdigest() == doc["prompt_sha256"]
        assert key == doc["expected_json"] and key not in prompt

    calls = graded = correct = missing = 0
    for call in study["calls"]:
        if not call["grades"]:
            missing += 1
            continue
        doc = index[call["prompt_sha256"]]
        key = json.loads(doc["expected_json"])
        grades = grade_orders(call["answer"], key)
        assert len(grades) == 15
        assert grades == {g["skill"]: g["passed"] for g in call["grades"]}
        expected = {"work_order_accuracy": sum(grades.values()) / 15}
        assert task.process_results(doc, [call["answer"]]) == expected
        calls += 1
        graded += len(grades)
        correct += sum(grades.values())
    assert (calls, graded, correct, missing) == (205, 3075, 2786, 5)
    print(f"Reproduced {graded:,} decisions in {calls} replies. {correct:,} correct.")
    print(f"Excluded {missing} calls without a reply.")

    # A test double returns the published key, with a check on each actual
    # request. A live evaluation uses the harness CLI and never this class.
    keys = {doc["prompt"]: doc["expected_json"] for doc in docs}

    class Reference(DummyLM):
        def generate_until(self, requests, **kwargs):
            assert Counter(r.arguments[0] for r in requests) == Counter(keys.keys())
            return [keys[r.arguments[0]] for r in requests]

    result = simple_evaluate(
        model=Reference(),
        tasks=[TASK],
        task_manager=manager,
        bootstrap_iters=0,
        log_samples=True,
    )
    assert result["results"][TASK]["work_order_accuracy,none"] == 1.0
    assert len(result["samples"][TASK]) == 5
    print("Verified five original prompts and 75/75 reference decisions.")


if __name__ == "__main__":
    main()
