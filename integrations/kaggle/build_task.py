"""Generate a self-contained Kaggle Benchmarks task from the signed public study."""

import argparse
import hashlib
import json
import subprocess
import tempfile
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STUDY = ROOT / "studies/record-changes"
CONDITIONS = ("single", "history", "reverse", "update", "exceptions")
EXPECTED = "b925c5c0bbb48f55b3311307e89cac159be4284c637eb5b5fc49c8e3c516ae09"
SLUG = "workgrade-changing-instructions"

INTRO = """# Workgrade · Changing instructions

A shop needs 39 more gaskets. A supplier sells bags of ten. How many bags will cover the shortage?

Workgrade by Utlyze tests whether a model can find the current instruction, calculate the amount and choose an action. Each of five separate prompts contains the same 15 fictional jobs. The dates, order and availability of records change. A withdrawn approval may require the model to stop and ask.

The final cell sends five prompts to the selected model. Running it uses model quota. Only the original text of each prompt goes to the model. No tools, external files or judge model are needed.

[See the order](https://workgrade.org/research/?test=repeat&industry=manufacturing_logistics&model=gpt-5.6-luna&slot=history&utm_source=kaggle&utm_medium=referral&utm_campaign=records#order) · [Compare the published results](https://workgrade.org/results/?study=records&utm_source=kaggle&utm_medium=referral&utm_campaign=records) · [View the source](https://github.com/WorkgradeAI/workgrade-benchmarks/tree/main/integrations/kaggle)
"""

SCORING = """## How to read the score

A job earns one point for the correct record, amount and action together. The task prints the number correct out of 15 in each condition and returns the total divided by 75. The 75 decisions cover 15 recurring jobs. They do not represent 75 independent customers.

Malformed JSON, repeated keys or unexpected job IDs cost all 15 points in that reply. An empty object is a returned answer worth zero. A missing response leaves the run incomplete.

The [original study](https://github.com/WorkgradeAI/workgrade-benchmarks/tree/main/studies/record-changes) included two additional repeats of the history prompt. This exercise uses that prompt once. Compare only matching conditions, model versions and settings. Record your model and run date. These are public practice items.

Source data © 2026 Utlyze and Workgrade Contributors, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Five public prompts and keys reorganized without changing the prompts. The original scoring code is reproduced under the MIT license below.
"""

TASK = '''@kbench.task(name="Workgrade Changing Instructions")
def workgrade_changing_instructions(llm) -> float:
    """Check the approval, amount and action for 15 jobs in five independent chats."""
    correct = 0
    for condition, prompt in PROMPTS.items():
        with kbench.chats.new(condition):
            reply = llm.prompt(prompt)
        if not isinstance(reply, str) or not reply.strip():
            raise ValueError(f"Missing reply for {condition}. Run incomplete.")
        grades = grade(reply, KEYS[condition])
        passed = sum(grades.values())
        correct += passed
        print(f"{condition:12s}  {passed:2d}/15")
    print(f"Total         {correct:2d}/75 decisions")
    return correct / 75


workgrade_run = workgrade_changing_instructions.run(kbench.llm)
'''


def material():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "prompts.jsonl"
        # The exporter checks the study signature, source digest and recorded grades.
        subprocess.run(["node", str(STUDY / "prompts.mjs"), str(path)], check=True)
        payload = path.read_bytes()
    if hashlib.sha256(payload).hexdigest() != EXPECTED:
        raise ValueError("Expected the December 2026 prompt release")
    rows = [json.loads(line) for line in payload.splitlines()]
    if tuple(row["condition"] for row in rows) != CONDITIONS:
        raise ValueError("Expected five unique prompts in study order")
    return rows


def cells():
    rows = material()
    keys = {r["condition"]: json.loads(r["expected_json"]) for r in rows}
    if any(len(key) != 15 for key in keys.values()):
        raise ValueError("Each condition needs a key for all 15 jobs")
    prompts = {r["condition"]: r["prompt"] for r in rows}
    # A code cell must not accidentally contain a new percent-format cell boundary.
    if any('"""' in s or "\\" in s or "\n# %%" in s for s in prompts.values()):
        raise ValueError("Unexpected delimiter in prompt")
    body = "PROMPTS = {\n" + "".join(
        f'    "{name}": """{text}""",\n' for name, text in prompts.items()
    ) + "}\n"
    key_source = "KEYS = json.loads('''\n" + json.dumps(keys, indent=1) + "\n''')\n"
    grader = (HERE.parent / "codabench/scoring_program/orders.py").read_text(encoding="utf-8")
    # Expand the short regex flag in the notebook for readers.
    grader = grader.replace("flags=re.I)", "flags=re.IGNORECASE)")
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    return [
        ("markdown", INTRO),
        ("code", "import kaggle_benchmarks as kbench\n"),
        ("markdown", "## Five original prompts\n\nOnly these strings are used in model requests.\n"),
        ("code", body),
        ("markdown", SCORING + "\n" + textwrap.indent(license_text, "    ")),
        ("code", grader),
        ("code", key_source),
        ("markdown", "## Run five fresh chats\n\nSelect a model before running this cell.\n"),
        ("code", TASK),
    ]


def build(target):
    parts = cells()
    source = []
    notebook = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}},
        "cells": [],
    }
    for i, (kind, text) in enumerate(parts):
        data = {"cell_type": kind, "metadata": {}, "id": f"workgrade-{i}", "source": text.splitlines(True)}
        if kind == "code":
            data.update(outputs=[], execution_count=None)
            source.append("# %%\n" + text.rstrip())
        else:
            source.append("# %% [markdown]\n" + "\n".join(("# " + s).rstrip() for s in text.splitlines()))
        notebook["cells"].append(data)
    python = "\n\n".join(source) + "\n"
    compile(python, SLUG + ".py", "exec")
    target.mkdir(parents=True, exist_ok=False)
    for ext, body in [(".py", python), (".ipynb", json.dumps(notebook, ensure_ascii=False, indent=1) + "\n")]:
        path = target / (SLUG + ext)
        path.write_bytes(body.encode("utf-8"))
        print(hashlib.sha256(path.read_bytes()).hexdigest(), path.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for the notebook and percent-format Python")
    build(parser.parse_args().output)
