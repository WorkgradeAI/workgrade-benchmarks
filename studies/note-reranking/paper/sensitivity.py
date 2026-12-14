"""Post hoc sensitivity checks. The original and diagnostic scores are never pooled."""

from __future__ import annotations

import csv
import math
from collections import Counter

from audit import HERE, check, load_key, put, read_json, table, unpack
from probe import variations

PILOT = {"Operations", "Finance", "Hospitality", "Construction"}


def read(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def shortcut(notes):
    """Use no requests or labels. Choose the only first word ending in 's', else the first note."""
    matches = [i for i, note in enumerate(notes) if note.split()[0].endswith("s")]
    return len(matches), matches[0] if len(matches) == 1 else 0


def cases(key):
    results = []
    for a in key["accounts"]:
        qs = a["questions"]
        count, top = shortcut(a["notes"])
        hits = [int(q["key"] == top) for q in qs]
        check(sum(hits) == 1, "Each note must be correct exactly once")
        results.append(
            {
                "account": qs[0]["id"],
                "area": a["area"],
                "cohort": "pilot" if a["area"] in PILOT else "expansion",
                "matches": count,
                "chosen": a["ids"][top],
                "hits": sum(hits),
                "current": hits[0],
                "previous": hits[1],
                "both": hits[0] * hits[1],
            }
        )
    return results


def breakdown(dest, key, models):
    rows = read(dest / "by-account.csv")
    check(len(rows) == len(models) * 90, "Missing accounts")
    extra = cases(key)
    table(dest / "word-end.csv", extra)
    trained = list(models)[3:]
    group = {}
    for system in models:
        group[system] = [r for r in rows if r["system"] == system]
    group["post-hoc-final-s"] = extra
    result = []
    for system, account_rows in group.items():
        check(
            [r["account"] for r in account_rows] == [r["account"] for r in extra], "Account order"
        )
        for cohort, n in [("pilot", 24), ("expansion", 66), ("all", 90)]:
            keep = [
                r
                for r, flags in zip(account_rows, extra, strict=True)
                if cohort == "all" or flags["cohort"] == cohort
            ]
            check(len(keep) == n, "Cohort coverage")
            counts = {
                k: sum(int(r[k]) for r in keep) for k in ("current", "previous", "both", "hits")
            }
            result.append(
                {
                    "system": system,
                    "cohort": cohort,
                    "accounts": n,
                    **counts,
                    "paired_rate": round(counts["both"] / n, 6),
                }
            )
    table(dest / "cohorts.csv", result)
    unique = Counter()
    for i in range(90):
        passed = [s for s in trained if int(group[s][i]["both"])]
        if len(passed) == 1:
            unique[passed[0]] += 1
    return {s: unique[s] for s in trained}


def tied_ranks(answers, q, a):
    values = answers[q["id"]]
    target = a["ids"][q["key"]]
    actual = values[target]
    n = 1 + sum(x > actual for x in values.values())
    last = sum(x >= actual for x in values.values())
    return n, last, len(set(values.values())) < 4


def checks(dest, intervals=False):
    key = load_key()
    models = read_json(HERE / "metadata.json")
    accounts = key["accounts"]
    unique = breakdown(dest, key, models)
    bm25, _ = unpack(HERE / "recorded", "bm25", models["bm25"])
    ranks = [[tied_ranks(bm25, q, a) for q in a["questions"]] for a in accounts]
    ties = [r for group in ranks for r in group]
    diagnostics = {
        "only_trained_system_to_get_both": unique,
        "bm25_any_rank_ties": sum(tied for _, _, tied in ties),
        "bm25_nonleading_answer_ties": sum(1 < i < j for i, j, _ in ties),
    }
    for column, bound in [(0, "best"), (1, "worst")]:
        ranked = [entry[column] for entry in ties]
        diagnostics["bm25_" + bound] = {
            "hits": ranked.count(1),
            "mrr": round(sum(1 / r for r in ranked) / 360, 6),
            "ndcg": round(sum(1 / math.log2(1 + r) for r in ranked) / 360, 6),
        }
    for k in ("bge-rerank", "qwen-rerank"):
        pred, _ = unpack(HERE / "recorded", k, models[k])
        now = []
        for a in accounts:
            x, y = a["questions"][:2]
            cur, earlier = a["ids"][x["key"]], a["ids"][y["key"]]
            xrow, yrow = pred[x["id"]], pred[y["id"]]

            def logit(v, k=k):
                check(0 < v < 1, (k, "logit domain"))
                return math.log(v / (1 - v))

            now.append(
                logit(xrow[cur]) - logit(xrow[earlier]) > logit(yrow[cur]) - logit(yrow[earlier])
            )
        diagnostics[k + "_larger_logit_margin"] = sum(now)
    variants = variations(key)
    diagnostics["matching_bm25_vectors"] = {}
    added, _ = unpack(HERE / "probe-recorded", "bm25", models["bm25"])
    for j, name in enumerate(["current_previous", "now_before"]):
        pairs = [
            [variants[q["id"]][0] for q in a["questions"][j * 2 : j * 2 + 2]] for a in accounts
        ]
        diagnostics["matching_bm25_vectors"][name] = sum(added[x] == added[y] for x, y in pairs)
    put(dest / "sensitivity.json", diagnostics)
    if intervals:
        bootstrap(dest, accounts, ranks)


def bootstrap(dest, accounts, ranks):
    """Perturb tie choices or resampling unit, keeping the account as a complete pair."""
    import numpy as np
    from diagnostics import SEED, N

    def rng():
        return np.random.Generator(np.random.PCG64(SEED))

    areas = sorted({a["area"] for a in accounts})
    groups = np.array([[i for i, a in enumerate(accounts) if a["area"] == name] for name in areas])
    check(groups.shape == (15, 6), "Expected fifteen areas and six accounts apiece")
    draw = rng().integers(0, 6, size=(N, 15, 6))
    fixed = groups[np.arange(15)[None, :, None], draw].reshape(N, 90)
    by_area = groups[rng().integers(0, 15, size=(N, 15))].reshape(N, 90)
    data = read(dest / "by-account.csv")

    def observed(system):
        choices = [r for r in data if r["system"] == system]
        check(
            [r["account"] for r in choices] == [a["questions"][0]["id"] for a in accounts],
            "Alignment",
        )
        return np.array([int(r["both"]) for r in choices])

    def interval(values, indices):
        low, high = np.quantile(values[indices].mean(axis=1), [0.025, 0.975], method="linear")
        return [round(float(v), 6) for v in [values.mean(), low, high]]

    bge = observed("bge")
    stats = {"fixed_areas": interval(bge, fixed), "resampled_areas": interval(bge, by_area)}
    for k in ["bm25", "e5", "qwen-rerank", "minilm"]:
        stats["bge_minus_" + k] = interval(bge - observed(k), fixed)
    for column, label in enumerate(["best", "worst"]):
        alt = np.array([int(all(r[column] == 1 for r in a[:2])) for a in ranks])
        stats["bge_minus_bm25_" + label] = interval(bge - alt, fixed)
    put(dest / "sensitivity-intervals.json", stats)


if __name__ == "__main__":
    raise SystemExit("Run replay.py to include these checks.")
