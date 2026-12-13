"""Rebuild the public Codabench exercise and its standalone practice ZIP."""

import argparse
import hashlib
import json
import subprocess
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1] / "studies/record-changes"
PROMPTS_SHA256 = "b925c5c0bbb48f55b3311307e89cac159be4284c637eb5b5fc49c8e3c516ae09"
CONDITIONS = ("single", "history", "reverse", "update", "exceptions")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def archive(path, contents):
    with zipfile.ZipFile(path, "x") as output:
        for name, data in sorted(contents.items()):
            info = zipfile.ZipInfo(name, (2026, 12, 13, 12, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            output.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    print(f"{digest(path.read_bytes())}  {path.name}")


def material():
    # The public exporter verifies the study signature and replays the original grades.
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "prompts.jsonl"
        subprocess.run(["node", str(STUDY / "prompts.mjs"), str(path)], check=True)
        payload = path.read_bytes()
    if digest(payload) != PROMPTS_SHA256:
        raise ValueError("Expected the December 2026 changing-instructions study")
    rows = [json.loads(line) for line in payload.splitlines()]
    if tuple(row["condition"] for row in rows) != CONDITIONS:
        raise ValueError("Expected all five original prompts in release order")

    files = {}
    for name in (
        "competition.yaml", "logo.png", "pages/overview.md", "pages/participation.md",
        "pages/scoring.md", "pages/sources.md", "pages/try.md",
        "scoring_program/metadata.yaml", "starting_kit/check.py", "starting_kit/README.md",
    ):
        files[name] = (HERE / name).read_bytes()
    for name in ("LICENSE", "scoring.py", "orders.py"):
        source = (HERE / "scoring_program" / name).read_bytes()
        files["scoring_program/" + name] = files["starting_kit/" + name] = source

    answers = {}
    hashes = []
    for row in rows:
        condition = row["condition"]
        filename = condition + ".txt"
        prompt = row["prompt"].encode("utf-8")
        answers[condition] = json.loads(row["expected_json"])
        hashes.append(digest(prompt) + "  " + filename)
        files["public_data/" + filename] = files["starting_kit/prompts/" + filename] = prompt
        # The demo omits 15 answers so a healthy grader reports 60/75.
        example = b"{}" if condition == "exceptions" else row["expected_json"].encode("utf-8")
        files["solution/" + filename] = files["starting_kit/example/" + filename] = example

    keys = (json.dumps(answers, indent=2) + "\n").encode("utf-8")
    sums = ("\n".join(hashes) + "\n").encode("ascii")
    files["reference_data/expected.json"] = files["starting_kit/expected.json"] = keys
    files["public_data/SHA256SUMS"] = files["starting_kit/prompts/SHA256SUMS"] = sums
    return files


def build(destination):
    files = material()
    kit = {k.removeprefix("starting_kit/"): v for k, v in files.items()
           if k.startswith("starting_kit/")}
    destination.mkdir(parents=True, exist_ok=False)
    archive(destination / "workgrade-codabench.zip", files)
    archive(destination / "workgrade-practice.zip", kit)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="A new directory for the two archives")
    build(parser.parse_args().output)
