"""Read the five public examples and replay them through an unmodified OpenEnv client."""
import hashlib
import json
import sys
from urllib.request import Request, urlopen

from openenv.core import GenericEnvClient


def get(endpoint, path):
    req = Request(endpoint + path, headers={"User-Agent": "Workgrade-OpenEnv-check/1.0"})
    with urlopen(req, timeout=35) as response:
        return json.load(response)


def replay(endpoint):
    assert get(endpoint, "/health")["status"] == "healthy"
    assert get(endpoint, "/metadata")["name"] == "workgrade_orders"
    assert "answer" in get(endpoint, "/schema")["action"]["properties"]
    examples = get(endpoint, "/orders")["versions"]
    assert [r["condition"] for r in examples] == ["single", "history", "reverse", "update", "exceptions"]
    scores = []
    with GenericEnvClient(base_url=endpoint).sync() as client:
        for item in examples:
            start = client.reset(seed=item["seed"])
            prompt = start.observation["prompt"]
            assert hashlib.sha256(prompt.encode()).hexdigest() == item["prompt_sha256"]
            assert prompt == item["prompt"]
            end = client.step({"answer": item["sample"]})
            hits = end.observation["correct"]
            assert end.done and end.reward == hits / 15
            assert sum(end.observation["grades"].values()) == hits
            scores.append(hits)
    assert scores == [14, 14, 15, 15, 15]
    print("Recorded GPT-5.6 Luna example scores", scores, "total", sum(scores), "of 75")


if __name__ == "__main__":
    replay(sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "https://openenv.workgrade.org")
