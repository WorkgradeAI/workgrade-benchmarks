"""Prepare an isolated Docker build context from the public Workgrade repository."""

import argparse
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def prepare(out):
    out = out.resolve()
    out.mkdir(parents=True)
    for name in ("Dockerfile", "requirements.txt", "judge.py", "NOTICE.md"):
        shutil.copyfile(HERE / name, out / name)
    shutil.copyfile(ROOT / "LICENSE", out / "LICENSE")
    scorer = ROOT / "integrations/prime/src/workgrade_record_changes/scoring.py"
    shutil.copyfile(scorer, out / "scoring.py")
    subprocess.run(
        [
            "node",
            "--require",
            "./harness/deny-network.cjs",
            "studies/record-changes/prompts.mjs",
            str(out / "prompts.jsonl"),
        ],
        cwd=ROOT,
        check=True,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path, help="A new directory")
    prepare(cli.parse_args().directory)
