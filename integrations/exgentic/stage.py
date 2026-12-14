"""Stage the public adapter and verified study in a new Exgentic benchmark folder."""

import argparse
import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def prepare(checkout):
    target = checkout.resolve() / "src" / "exgentic" / "benchmarks" / "workgrade"
    if not (target.parent.parent / "core" / "benchmark.py").is_file():
        raise ValueError("Expected an Exgentic source checkout")
    if target.exists():
        raise FileExistsError(f"Workgrade already exists at {target}")
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".stage-") as tmp:
        stage = Path(tmp) / "workgrade"
        stage.mkdir()
        for name in ("__init__.py", "workgrade_benchmark.py", "workgrade_eval.py"):
            shutil.copyfile(HERE / "workgrade" / name, stage / name)
        shutil.copyfile(ROOT / "LICENSE", stage / "LICENSE")
        scorer = ROOT / "integrations" / "prime" / "src" / "workgrade_record_changes" / "scoring.py"
        shutil.copyfile(scorer, stage / "scoring.py")
        subprocess.run(
            ["node", "--require", "./harness/deny-network.cjs",
             "studies/record-changes/prompts.mjs", str(stage / "prompts.jsonl")],
            cwd=ROOT,
            check=True,
        )
        for name, expected in (
            ("scoring.py", "21a4ed614cd4f71903d9a326ac86ea372c60750af728ae98774fb6e5fa069428"),
            ("prompts.jsonl", "b925c5c0bbb48f55b3311307e89cac159be4284c637eb5b5fc49c8e3c516ae09"),
        ):
            if hashlib.sha256((stage / name).read_bytes()).hexdigest() != expected:
                raise ValueError(f"Unexpected bytes in {name}")
        stage.rename(target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    print(prepare(parser.parse_args().checkout))
