"""Run from a clean checkout after build.py. No model inference or network calls."""
import json
from pathlib import Path
import sys

PACKAGE = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(PACKAGE.parent))
from workgrade_orders import WorkgradeOrdersAction as Action
from workgrade_orders.server.workgrade_orders_environment import (
    CONDITIONS, WorkgradeOrdersEnvironment as Orders, prompts,
)

ROOT = Path(__file__).resolve().parents[3]
study = json.loads((ROOT / "studies/record-changes/context-study.json").read_bytes())
server = Orders()
try:
    server.step(Action(answer="{}"))
    raise AssertionError("Accepted before reset")
except ValueError:
    pass

for seed, row in enumerate(prompts()):
    start = server.reset(seed=seed, episode_id=f"job{seed}")
    assert server.state.episode_id == f"job{seed}"
    assert start.prompt == study["prompts"][row["prompt_sha256"]]
    assert start.correct is None and not start.grades and not start.done
    assert server.state.step_count == 0
    for raw, score in [
        (row["expected_json"], 15), ("```json\n" + row["expected_json"] + "\n```", 15),
        ("{}", 0), ("not JSON", 0), ("null", 0), ("[]", 0),
        ('{"extra": 1,' + row["expected_json"][1:], 0),
        ('{"con03": null,' + row["expected_json"][1:], 0),
    ]:
        server.reset(seed=seed)
        end = server.step(Action(answer=raw))
        assert end.done and end.correct == score and end.reward == score / 15
        assert server.state.step_count == 1
        try:
            server.step(Action(answer=raw))
            raise AssertionError("Accepted after completion")
        except ValueError:
            pass

returned = correct = missed = cases = 0
for call in study["calls"]:
    if not call.get("grades"):
        missed += 1
        continue
    seed = CONDITIONS.index({"repeat2": "history", "repeat3": "history"}.get(call["variant"], call["variant"]))
    reset = server.reset(seed=seed)
    assert reset.prompt_sha256 == call["prompt_sha256"]
    obs = server.step(Action(answer=call["answer"]))
    assert obs.grades == {g["skill"]: g["passed"] for g in call["grades"]}
    assert obs.correct == sum(obs.grades.values())
    assert obs.done and obs.reward == obs.correct / 15
    returned += 1
    cases += len(obs.grades)
    correct += obs.correct
assert (returned, missed, cases, correct) == (205, 5, 3075, 2786)
print(f"Matched {cases:,} individual decisions on {returned} replies. {correct:,} passed. {missed} missing calls got no grade.")
from fastapi.testclient import TestClient
from workgrade_orders.server.app import app
with TestClient(app) as api:
    rows = api.get("/orders").json()["versions"]
    browser = api.get("/practice-data.json").json()["versions"]
    assert all("key" not in r for r in rows)
    assert [b["key"] for b in browser] == [json.loads(r["expected_json"]) for r in prompts()]
    assert api.get("/assets/scoring.mjs").status_code == 200
    assert [v["condition"] for v in rows] == list(CONDITIONS)
    for v, expected in zip(rows, [14, 14, 15, 15, 15], strict=True):
        entry = {"condition": v["condition"], "prompt_sha256": v["prompt_sha256"], "answer": v["sample"]}
        result = api.post("/grade", json=entry)
        assert result.status_code == 200
        assert result.json()["correct"] == expected
        assert api.post("/grade", json={**entry, "prompt_sha256": "old"}).status_code == 409
    for path in ("/", "/practice", "/assets/site.css", "/assets/workgrade.svg", "/assets/practice.js", "/health"):
        assert api.get(path).status_code == 200, path
    assert api.get("/assets/prompts.jsonl").status_code == 404
    print("Reproduced all five recorded examples. Checked malformed input, stale prompts, browser routes and health.")
