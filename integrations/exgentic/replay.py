"""Check the three Exgentic examples against the published Workgrade orders without a model."""

import json
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1] / "studies" / "record-changes" / "context-study.json"
STUDY_HASH = "59074911d702286c33230977a3bf5c3c958a6ebc88eb5381af7c6aa88dc014ef"
EXAMPLES = (
    "43067f44d795c0571ae15f18a0bd6fb2e1cdd8a0e310ac86c3a19d23688a4394",
    "32e4b02482a7176a2a0a071cfc887661422a0f4976c4d2f3d915f589c31fd719",
    "43067f44d795c0571ae15f18a0bd6fb2e1cdd8a0e310ac86c3a19d23688a4394",
)
CONDITIONS = ("single", "history", "reverse", "update", "exceptions")


def read(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Unexpected bytes in {path.name}")
    return json.loads(data)


def replay():
    spec = spec_from_file_location("workgrade_grader", HERE.parent / "harbor" / "verify.py")
    verifier = module_from_spec(spec)
    spec.loader.exec_module(verifier)
    tasks = read(STUDY, STUDY_HASH)["tasks"]
    results = []
    for trial, digest in enumerate(EXAMPLES, 1):
        raw = read(HERE / f"qwen-{trial:02}.json", digest)
        if [row["condition"] for row in raw["responses"]] != list(CONDITIONS):
            raise ValueError("Each example needs all five conditions in order.")
        counts, misses, time_offsets = {}, {}, {}
        exception_checks, exception_totals = Counter(), Counter()
        for row in raw["responses"]:
            name = row["condition"]
            records = {t["skill"]: t["versions"][name] for t in tasks}
            key = {job: order["expected"] for job, order in records.items()}
            marks = verifier.grade(row["answer"], key)
            if len(key) != 15 or sum(marks.values()) != row["correct"]:
                raise ValueError(f"Could not reproduce {trial}, {name}")
            counts[name] = sum(marks.values())
            misses[name] = sorted(job for job in key if not marks[job])
            actual = verifier.parse(row["answer"])["hom02"]
            expected = key["hom02"]
            if actual[::2] == expected[::2] and type(actual[1]) is int:
                time_offsets[name] = actual[1] - expected[1]
            if name == "exceptions":
                for job, task in records.items():
                    tag = task["exception"]
                    exception_checks[tag] += int(marks[job])
                    exception_totals[tag] += 1
        total = sum(counts.values())
        results.append({
            "trial": trial,
            "by_condition": counts,
            "perfect_batches": sum(n == 15 for n in counts.values()),
            "correct_of_75": total,
            "benchmark_score": total / 75,
            "misses": misses,
            "arrival_minute_errors_with_right_record_and_action": time_offsets,
            "approval_checks": {key: [exception_checks[key], n] for key, n in exception_totals.items()},
        })
    return results


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
