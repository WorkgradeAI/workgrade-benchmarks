"""Exercise the same reward path that verifiers uses for actual model replies."""

import asyncio
import hashlib
import json
from pathlib import Path

import pytest
import verifiers.v1 as vf
from workgrade_record_changes.taskset import (
    CONDITIONS,
    WorkgradeConfig,
    WorkgradeRecordChanges,
    prompts,
)

STUDY = next(
    (
        p
        for folder in Path(__file__).resolve().parents
        if (p := folder / "studies/record-changes/context-study.json").is_file()
    ),
    None,
)


@pytest.fixture(scope="module")
def tasks():
    return list(WorkgradeRecordChanges(WorkgradeConfig()))


async def score(task, reply):
    trace = vf.Trace(
        task=vf.TraceTask.from_task(task),
        agent=vf.AgentInfo(config=vf.AgentConfig(), name="replay", trainable=False),
        root_reply=reply,
    )
    await task.score(trace)
    assert len(trace.rewards) == 1
    return trace.reward


def test_five_conditions(tasks):
    assert [t.data.id for t in tasks] == list(CONDITIONS)
    for task in tasks:
        data = task.data
        assert data.system_prompt is None and data.expected_json not in data.prompt
        assert len(json.loads(data.expected_json)) == 15
        assert asyncio.run(score(task, data.expected_json)) == 1.0
        assert asyncio.run(score(task, "")) == 0
        assert asyncio.run(task.validate(None))


def test_one_wrong_order(tasks):
    for task in tasks:
        key = json.loads(task.data.expected_json)
        job = next(k for k, v in key.items() if v[1] is not None)
        key[job][1] += 1
        assert asyncio.run(score(task, json.dumps(key))) == pytest.approx(14 / 15)


def test_duplicate_and_extra_keys(tasks):
    task = tasks[0]
    body = task.data.expected_json
    key = json.loads(body)
    duplicate = json.dumps(next(iter(key)))
    assert asyncio.run(score(task, "{" + duplicate + ": null," + body[1:])) == 0
    assert asyncio.run(score(task, json.dumps({**key, "extra": None}))) == 0


def test_altered_snapshot(tmp_path):
    path = tmp_path / "prompts.jsonl"
    path.write_text("{}\n")
    with pytest.raises(ValueError, match="snapshot"):
        prompts(path)


@pytest.mark.skipif(STUDY is None, reason="Replay requires Workgrade repository")
def test_every_published_grade(tasks):
    assert STUDY is not None
    data = STUDY.read_bytes()
    assert (
        hashlib.sha256(data).hexdigest()
        == "59074911d702286c33230977a3bf5c3c958a6ebc88eb5381af7c6aa88dc014ef"
    )
    study = json.loads(data)
    by_hash = {hashlib.sha256(t.data.prompt.encode()).hexdigest(): t for t in tasks}
    assert set(by_hash) == set(study["prompts"])
    calls = missing = graded = correct = 0
    for call in study["calls"]:
        if not call["grades"]:
            missing += 1
            continue
        task = by_hash[call["prompt_sha256"]]
        found = task.decisions(call["answer"])
        assert found == {g["skill"]: g["passed"] for g in call["grades"]}
        assert asyncio.run(score(task, call["answer"])) == sum(found.values()) / 15
        calls += 1
        correct += sum(found.values())
        graded += len(found)
    assert (calls, missing, graded, correct) == (205, 5, 3075, 2786)
