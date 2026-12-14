"""Submit the verified reference reply to a local, public practice environment."""
import argparse
import json
from pathlib import Path

from workgrade_orders import WorkgradeOrdersAction, WorkgradeOrdersEnv


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    bundle = Path(__file__).resolve().parents[1] / "server/prompts.jsonl"
    records = {r["prompt_sha256"]: r for r in map(json.loads, bundle.read_bytes().splitlines())}
    with WorkgradeOrdersEnv(base_url=args.url).sync() as client:
        first = client.reset(seed=args.seed)
        row = records[first.observation.prompt_sha256]
        end = client.step(WorkgradeOrdersAction(answer=row["expected_json"]))
        if not end.done or end.reward != 1.0 or end.observation.correct != 15:
            raise ValueError("The reference reply did not pass all 15 work orders")
        print(json.dumps({"condition": row["condition"], "reward": end.reward}))


if __name__ == "__main__":
    main()
