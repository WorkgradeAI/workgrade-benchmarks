"""Descriptive analysis of Workgrade note rankings. Requires NumPy."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import numpy as np
from audit import HERE, ROLES, analyze, check, put, table

MEASURES = ["hits", *ROLES, "both", "same", "changed_without_both", "old_when_current", "all_four"]
SEED = 12142026
N = 20000


def compute(folder, dest):
    totals, by_account, by_query = analyze(folder, dest)
    models = [r["system"] for r in totals]
    blocks = [r for r in by_account if r["system"] == models[0]]
    areas = sorted({r["area"] for r in blocks})
    ids = [r["account"] for r in blocks]
    groups = np.array([[i for i, r in enumerate(blocks) if r["area"] == s] for s in areas])
    check(groups.shape == (15, 6) and len(set(ids)) == 90, "Clusters")
    raw = np.array([[r[k] for k in MEASURES] for r in by_account], dtype=np.int32)
    check([r["account"] for r in by_account] == ids * len(models), "Same order")
    data = raw.reshape(len(models), 90, len(MEASURES)).transpose(1, 0, 2)
    rng = np.random.Generator(np.random.PCG64(SEED))
    sampled = rng.integers(0, 6, size=(N, 15, 6))
    index = groups[np.arange(15)[None, :, None], sampled].reshape(N, 90)
    counts = np.array([np.bincount(row, minlength=90) for row in index], dtype=np.float64)
    check(np.all(counts[:, groups].sum(axis=2) == 6), "Stratum membership")
    denominators = np.array([4] + [1] * (len(MEASURES) - 1))
    samples = (counts @ data.reshape(90, -1)).reshape(N, len(models), len(MEASURES)) / (
        90 * denominators
    )
    rate = data.mean(axis=0) / denominators
    leave = (data.sum(axis=0)[None, :, :] - data[groups].sum(axis=1)) / (84 * denominators)
    # Sensitivity: omit a whole account if a blinded AI reading flagged either of its two key requests.
    with (HERE / "concerns.csv").open(encoding="utf-8") as f:
        flagged = {v["query_id"] for v in csv.DictReader(f)}
    affected = {v["account"] for v in by_query if v["query_id"] in flagged}
    check(len(affected) == len(flagged) == 9, "Expected nine distinct flagged accounts")
    keep = [i for i, v in enumerate(ids) if v not in affected]
    diagnostics = []

    def interval(numbers):
        lo, hi = np.quantile(numbers, [0.025, 0.975], method="linear")
        return round(float(lo), 6), round(float(hi), 6)

    for i, k in enumerate(models):
        for j, metric in enumerate(MEASURES):
            lo, hi = interval(samples[:, i, j])
            diagnostics.append(
                {
                    "system": k,
                    "metric": metric,
                    "count": int(data[:, i, j].sum()),
                    "total": 90 * int(denominators[j]),
                    "rate": round(float(rate[i, j]), 6),
                    "low": lo,
                    "high": hi,
                    "omit_area_low": round(float(leave[:, i, j].min()), 6),
                    "omit_area_high": round(float(leave[:, i, j].max()), 6),
                    "unflagged_count": int(data[keep, i, j].sum()),
                    "unflagged_total": len(keep) * int(denominators[j]),
                }
            )
    table(dest / "intervals.csv", diagnostics)
    comparisons = []
    for reference in ["minilm", "bm25"]:
        ref = models.index(reference)
        for i, k in enumerate(models):
            if i == ref:
                continue
            for metric in ("hits", "both", "current"):
                j = MEASURES.index(metric)
                lo, hi = interval(samples[:, i, j] - samples[:, ref, j])
                delta = data[:, i, j] - data[:, ref, j]
                comparisons.append(
                    {
                        "system": k,
                        "reference": reference,
                        "metric": metric,
                        "difference": round(float(rate[i, j] - rate[ref, j]), 6),
                        "low": lo,
                        "high": hi,
                        "improved_accounts": int((delta > 0).sum()),
                        "worsened_accounts": int((delta < 0).sum()),
                        "same_count_accounts": int((delta == 0).sum()),
                    }
                )
    table(dest / "paired-differences.csv", comparisons)
    by_area = []
    for area, group in zip(areas, groups):
        for i, k in enumerate(models):
            by_area.append(
                dict(
                    area=area,
                    system=k,
                    accounts=6,
                    **{m: int(data[group, i, j].sum()) for j, m in enumerate(MEASURES)},
                )
            )
    table(dest / "by-area.csv", by_area)
    lexical = []
    for definition in ("words_delta", "words_all_delta"):
        for role in ROLES[:2]:
            for k in models:
                rows = [r for r in by_query if r["system"] == k and r["role"] == role]
                check(len(rows) == 90, k)
                for sign, name in ((-1, "fewer"), (0, "equal"), (1, "more")):
                    part = [r for r in rows if (r[definition] > 0) - (r[definition] < 0) == sign]
                    lexical.append(
                        {
                            "system": k,
                            "role": role,
                            "definition": definition,
                            "correct_note_shares": name,
                            "n": len(part),
                            "hits": sum(r["first_correct"] for r in part),
                        }
                    )
    table(dest / "overlap.csv", lexical)
    put(
        dest / "settings.json",
        {
            "seed": SEED,
            "bootstrap_draws": N,
            "rng": "NumPy PCG64",
            "resample_unit": "account",
            "strata": areas,
            "omitted_in_sensitivity_only": sorted(affected),
            "numpy": np.__version__,
        },
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, default=HERE / "recorded")
    p.add_argument("--out", type=Path, default=HERE / "analysis")
    a = p.parse_args()
    compute(a.input, a.out)
