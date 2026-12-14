"""Run the five signed prompts through Exgentic's LiteLLM agent and a local Ollama model."""

import argparse
import json
import os
from pathlib import Path
from urllib.request import urlopen


def run(directory, model, endpoint="http://127.0.0.1:11434"):
    os.environ["EXGENTIC_LITELLM_CACHING"] = "false"
    os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"
    import litellm
    from exgentic import evaluate
    from exgentic.benchmarks.workgrade import register

    register()
    with urlopen(endpoint + "/api/tags", timeout=15) as response:
        installed = json.load(response)["models"]
    entry, = [m for m in installed if m["name"] == model]
    directory = directory.resolve()
    directory.mkdir(parents=True, mode=0o700)
    identifier = "openai/" + model
    # There is no metered API fee for this local model. Hardware and power are unmeasured.
    litellm.register_model({
        identifier: {
            "input_cost_per_token": 0.0,
            "output_cost_per_token": 0.0,
            "litellm_provider": "openai",
            "mode": "chat",
        }
    })
    results = evaluate(
        benchmark="workgrade",
        subset="changing_instructions",
        agent="tool_calling",
        model=identifier,
        agent_kwargs={
            "runner": "direct",
            "enable_tool_shortlisting": False,
            "model_settings": {"max_tokens": 8192, "temperature": 0.0, "num_retries": 0},
            "litellm_params_extra": {"api_base": endpoint + "/v1", "api_key": "local", "timeout": 600},
        },
        max_workers=1,
        run_id="workgrade",
        output_dir=str(directory),
    )
    summary = results.model_dump(mode="json")
    summary.update(local_model=model, local_digest=entry["digest"], local_cost_basis="API fees only")
    (directory / "run.json").write_text(json.dumps(summary, indent=2) + "\n")
    if (results.planned_sessions != 5 or results.total_sessions != 5 or results.percent_finished != 1
            or results.percent_error != 0 or results.benchmark_score is None
            or {row.task_id for row in results.session_results} !=
            {"single", "history", "reverse", "update", "exceptions"}):
        raise RuntimeError("Incomplete run. See the session reports before interpreting any grade.")
    print(json.dumps(results.benchmark_results, indent=2))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new output directory")
    parser.add_argument("--model", required=True, help="installed local model name from ollama list")
    args = parser.parse_args()
    run(args.destination, args.model)
