"""OpenEnv sessions and a small practice page using the same scorer."""
from functools import lru_cache
import json

from fastapi import HTTPException
from fastapi.responses import FileResponse
from openenv.core.env_server.http_server import create_app
from pydantic import BaseModel, Field

from workgrade_orders.models import WorkgradeOrdersAction, WorkgradeOrdersObservation
from workgrade_orders.server.workgrade_orders_environment import (
    WorkgradeOrdersEnvironment, DATA, LABELS, prompts,
)

app = create_app(
    WorkgradeOrdersEnvironment,
    WorkgradeOrdersAction,
    WorkgradeOrdersObservation,
    env_name="workgrade_orders",
    max_concurrent_envs=24,
    mode="simulation",
)


class PracticeReply(BaseModel):
    condition: str
    prompt_sha256: str
    answer: str = Field(description="Unedited model reply")


@lru_cache(maxsize=1)
def samples():
    return json.loads((DATA / "sample.json").read_bytes())


@app.get("/", include_in_schema=False)
@app.get("/practice", include_in_schema=False)
def practice():
    return FileResponse(DATA / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/assets/{asset}", include_in_schema=False)
def static_asset(asset: str):
    if asset not in ("site.css", "practice.js", "workgrade.svg", "scoring.mjs"):
        raise HTTPException(status_code=404)
    return FileResponse(DATA / asset, headers={"Cache-Control": "no-cache"})


@app.get("/orders")
def orders():
    """Published prompts and example replies. Grading keys stay out of the prompt."""
    return {
        "jobs": samples()["jobs"],
        "versions": [
            {"seed": i, "label": LABELS[i], "condition": row["condition"],
             "prompt": row["prompt"], "prompt_sha256": row["prompt_sha256"],
             "sample": samples()["answers"][row["condition"]]}
            for i, row in enumerate(prompts())
        ],
    }


@app.get("/practice-data.json", include_in_schema=False)
def practice_data():
    data = orders()
    for i, version in enumerate(data["versions"]):
        version["key"] = json.loads(prompts()[i]["expected_json"])
    return data


@app.post("/grade")
def grade(entry: PracticeReply):
    """Independent browser evaluations don't share session state."""
    for i, row in enumerate(prompts()):
        if entry.condition == row["condition"] and entry.prompt_sha256 == row["prompt_sha256"]:
            env = WorkgradeOrdersEnvironment()
            env.reset(seed=i)
            result = env.step(WorkgradeOrdersAction(answer=entry.answer))
            return {
                "condition": result.condition,
                "prompt_sha256": result.prompt_sha256,
                "grades": result.grades,
                "correct": result.correct,
                "total": result.total,
                "reward": result.reward,
                "expected": json.loads(row["expected_json"]),
            }
    raise HTTPException(status_code=409, detail="Choose the same prompt version as your reply.")


def main():
    import os
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))


if __name__ == "__main__":
    main()
