"""Run the note test on CPU with a local checkpoint and a fresh prediction cache."""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path, help="Local Transformers checkpoint with a tokenizer.")
    parser.add_argument("--output-dir", type=Path, default=Path("note-results"))
    args = parser.parse_args()
    model = args.model.expanduser().resolve()
    output = args.output_dir.expanduser().resolve()
    if not (model / "config.json").is_file():
        parser.error("Choose a local model directory containing config.json.")
    if output.is_relative_to(model):
        parser.error("Choose an output directory outside the model directory.")

    # LightEval 0.13 joins cache_dir and model_name as paths. An absolute
    # model name would put cached predictions inside the checkpoint itself.
    label = "model-" + re.sub(r"[^A-Za-z0-9_.-]", "_", model.name)[:80]
    with TemporaryDirectory(prefix="workgrade-") as work:
        (Path(work) / label).symlink_to(model, target_is_directory=True)
        output.mkdir(parents=True, exist_ok=True)
        run = Path(mkdtemp(dir=output, prefix=label + "-"))
        subprocess.run(
            [
                sys.executable,
                "-m",
                "lighteval",
                "accelerate",
                f"model_name=./{label},cache_dir=./cache,device=cpu,dtype=float32,batch_size=1",
                "workgrade_notes|0",
                "--custom-tasks",
                str(HERE / "workgrade_notes.py"),
                "--output-dir",
                str(run),
                "--save-details",
            ],
            cwd=work,
            env={**os.environ, "ACCELERATE_USE_CPU": "true"},
            check=True,
        )
    print(f"Results saved in {run}", flush=True)
    subprocess.run([sys.executable, str(HERE / "pairs.py"), str(run)], check=True)


if __name__ == "__main__":
    main()
