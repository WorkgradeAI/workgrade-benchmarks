"""Run four controls with the AgentBeats Gateway and a local image. No live models."""

import argparse
import json
import subprocess
import tempfile
from contextlib import ExitStack
from pathlib import Path
from uuid import uuid4

from stage import HERE, ROOT, prepare

GATEWAY = "ghcr.io/rdi-foundation/agentbeats-gateway@sha256:3f9976889c598092dc4273312ec431cbc48bbe064ff65b5613425f4990bc1d4c"
# This runs inside the test participant's container on a temporary internal network.
READ_RESULT = """
import json, time, urllib.request as u, urllib.error
for _ in range(150):
    try:
        with u.urlopen('http://gateway:8081/', timeout=2) as res:
            d = json.load(res)
            if d['status'] != 'running':
                print(json.dumps(d))
                break
    except (urllib.error.URLError, TimeoutError):
        pass
    time.sleep(1)
else:
    raise SystemExit('Timed out waiting for the AgentBeats Gateway')
"""


def docker(*args):
    return subprocess.check_output(["docker", *args], text=True, timeout=210).strip()


def run(image, case, answers, root):
    name = "wg-check-" + uuid4().hex[:12]
    controls = root / case
    controls.mkdir()
    (controls / "answers.json").write_text(json.dumps(answers))
    (controls / "answers.json").chmod(0o644)
    with ExitStack() as stack:
        docker("network", "create", "--internal", name)
        stack.callback(docker, "network", "rm", name)

        def start(alias, *args):
            container = docker(
                "create",
                "--platform",
                "linux/amd64",
                "--network",
                name,
                "--network-alias",
                alias,
                *args,
            )
            stack.callback(docker, "rm", "-f", container)
            if alias == "control":
                for src in (controls / "answers.json", HERE / "control.py"):
                    docker("cp", str(src), f"{container}:/tmp/{src.name}")
            docker("start", container)
            return container

        participant = start(
            "control",
            "-e",
            "TEST_HOST=0.0.0.0",
            image,
            "python",
            "/tmp/control.py",
        )
        judge = start("judge", "-e", "WORKGRADE_GATEWAY=http://gateway:8080", image)
        gateway = start(
            "gateway",
            "-e",
            'SERVICE_URLS={"green":"http://judge:9009","purple1":"http://control:9010"}',
            "-e",
            'PARTICIPANT_ROLES={"green":"workgrade","purple1":"agent"}',
            "-e",
            "ASSESSMENT_CONFIG={}",
            "-e",
            "UV_OFFLINE=1",
            GATEWAY,
        )
        try:
            response = json.loads(
                docker("exec", participant, "python", "-c", READ_RESULT)
            )
            if case == "missing":
                assert response == {"status": "failed", "results": []}, response
                print("missing · failed with no score", flush=True)
                return
            assert (
                response["status"] == "completed" and len(response["results"]) == 1
            ), response
            report = response["results"][0]
            assert report["max_score"] == 75 and report["distinct_jobs"] == 15
            assert report["score"] == {"key": 75, "empty": 0, "luna": 73}[case], report
            checks = report["passed_by_job"]
            assert (
                all(len(batch) == 15 for batch in checks.values()) and len(checks) == 5
            )
            assert (
                sum(sum(batch.values()) for batch in checks.values()) == report["score"]
            )
            if case == "luna":
                assert checks == recorded(), "The per-order Luna grades changed"
            print(
                case,
                report["score"],
                "/ 75",
                report["correct_by_condition"],
                flush=True,
            )
        except (subprocess.SubprocessError, ValueError, AssertionError, KeyError):
            for container in (judge, participant, gateway):
                print(docker("logs", "--tail", "18", container))
            raise


def luna():
    study = json.loads(
        (ROOT / "studies/record-changes/context-study.json").read_bytes()
    )
    return [
        c
        for c in study["calls"]
        if c["model"] == "gpt-5.6-luna" and c["variant"] not in {"repeat2", "repeat3"}
    ]


def recorded():
    return {
        c["variant"]: {g["skill"]: g["passed"] for g in c["grades"]} for c in luna()
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", help="Workgrade image to check")
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
        root = Path(tmp)
        prepare(root / "public")
        rows = [
            json.loads(line)
            for line in (root / "public/prompts.jsonl").read_text().splitlines()
        ]
        keys = {r["prompt_sha256"]: r["expected_json"] for r in rows}
        replays = {c["prompt_sha256"]: c["answer"] for c in luna()}
        assert len(keys) == len(replays) == 5 and keys.keys() == replays.keys()
        for case, answers in (
            ("key", keys),
            ("empty", dict.fromkeys(keys, "{}")),
            ("luna", replays),
            ("missing", {**keys, rows[-1]["prompt_sha256"]: None}),
        ):
            run(options.image, case, answers, root)


if __name__ == "__main__":
    main()
