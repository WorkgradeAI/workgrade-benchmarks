"""Build the public Space using the signed inputs in this checkout. Node 22+."""
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STUDY = ROOT / "studies/record-changes"
SAMPLE = "gpt-5.6-luna"
BASE = (
    "__init__.py", "client.py", "models.py", "pyproject.toml", "openenv.yaml",
    "discovery.json", "Dockerfile", "README.md", "server/__init__.py",
    "server/app.py", "server/workgrade_orders_environment.py",
    "server/index.html", "server/site.css", "server/practice.js", "server/scoring.mjs", "solution/solve.py",
)


def dump(path: Path, data: dict):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build(out: Path):
    if out.name != "workgrade_orders":
        raise ValueError("Use a new directory called workgrade_orders for this Python package.")
    out.mkdir(parents=True, exist_ok=False)
    for path in BASE:
        (out / path).parent.mkdir(parents=True, exist_ok=True)
        copyfile(HERE / path, out / path)
    copyfile(ROOT / "LICENSE", out / "LICENSE")
    copyfile(ROOT / "workgrade.svg", out / "server/workgrade.svg")
    copyfile(HERE.parent / "prime/src/workgrade_record_changes/scoring.py", out / "server/scoring.py")
    prompts = out / "server/prompts.jsonl"
    subprocess.run(["node", "--require", "./harness/deny-network.cjs",
                    "studies/record-changes/prompts.mjs", str(prompts.resolve())],
                   cwd=ROOT, check=True)
    raw = (STUDY / "context-study.json").read_bytes()
    receipt = json.loads((STUDY / "research-receipt.json").read_bytes())
    if sha256(raw).hexdigest() != receipt["payload"]["study_sha256"]:
        raise ValueError("Study does not match the verified receipt.")
    study = json.loads(raw)
    jobs = [{"id": t["skill"], "title": t["title"]} for t in study["tasks"]]
    records = [json.loads(line) for line in prompts.read_bytes().splitlines()]
    answers = {}
    for version in records:
        condition = version["condition"]
        call, = [c for c in study["calls"] if c["model"] == SAMPLE and c["variant"] == condition]
        if call["effort"] != "high" or call["prompt_sha256"] != version["prompt_sha256"]:
            raise ValueError("Recorded sample does not match the selected prompt.")
        if sha256(call["answer"].encode()).hexdigest() != call["answer_sha256"]:
            raise ValueError("Recorded answer checksum failed.")
        answers[condition] = call["answer"]
    dump(out / "server/sample.json", {"jobs": jobs, "answers": answers})
    (out / "validation").mkdir()
    dump(out / "validation/runtime.json", {
        "plan_schema_version": "1",
        "reset": {"episode_id": "workgrade-history", "seed": 1},
        "actions": [{"answer": answers["history"]}],
    })
    print("Built Workgrade OpenEnv with five verified prompts and five recorded examples.")


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
