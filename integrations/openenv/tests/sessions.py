"""Verify isolated sessions, published calls and reference scores through a server."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from threading import Barrier

PACKAGE = Path(sys.argv[1]).resolve()
HOST = sys.argv[2]
sys.path.insert(0, str(PACKAGE.parent))
from workgrade_orders import WorkgradeOrdersAction as Action, WorkgradeOrdersEnv
from workgrade_orders.server.workgrade_orders_environment import prompts

barrier = Barrier(5, timeout=75)


def visit(seed):
    row = prompts()[seed]
    with WorkgradeOrdersEnv(base_url=HOST).sync() as client:
        first = client.reset(seed=seed, episode_id=f"simultaneous-{seed}")
        assert first.observation.condition == row["condition"]
        assert sha256(first.observation.prompt.encode()).hexdigest() == row["prompt_sha256"]
        barrier.wait()
        assert client.state().episode_id == f"simultaneous-{seed}"
        answers = json.loads(row["expected_json"])
        partial = dict(list(answers.items())[:seed+1])
        end = client.step(Action(answer=json.dumps(partial)))
        assert end.observation.correct == seed+1 and end.done and end.reward == (seed+1)/15
        assert client.state().step_count == 1
        again = client.reset(seed=seed)
        assert again.observation.prompt == row["prompt"] and not again.done
        perfect = client.step(Action(answer=row["expected_json"]))
        assert perfect.reward == 1 and perfect.done
        client.reset(seed=seed)
        assert client.step(Action(answer="{}")).reward == 0
        return row["condition"], end.observation.correct


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=5) as pool:
        print("Five independent sessions, correct counts", list(pool.map(visit, range(5))))
    samples = json.loads((PACKAGE / "server/sample.json").read_bytes())
    with WorkgradeOrdersEnv(base_url=HOST).sync() as client:
        scores = []
        for seed, row in enumerate(prompts()):
            client.reset(seed=seed)
            result = client.step(Action(answer=samples["answers"][row["condition"]]))
            scores.append(result.observation.correct)
        assert scores == [14, 14, 15, 15, 15]
        print("Verified five recorded replies", scores, "total", sum(scores), "of 75")
