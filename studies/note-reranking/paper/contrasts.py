"""Replay the question-pair contrasts from saved scores, with no network or model."""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path

from audit import HERE, check, load_key, read_json, table, unpack
from probe import variations


def pair(a, pred, queries):
    """Read two first choices. Resolve score ties by descending note ID."""
    now, old = (a["ids"][v["key"]] for v in a["questions"][:2])
    roles = {
        a["ids"][v["key"]]: r
        for r, v in zip(
            ("current", "previous", "related", "administrative"), a["questions"], strict=True
        )
    }
    first = []
    gap = []
    ties = []
    tie_min = []
    tie_max = []
    for q, y in zip(queries, (now, old), strict=True):
        s = pred[q]
        check(
            set(s) == set(a["ids"])
            and all(type(z) in (int, float) and math.isfinite(z) for z in s.values()),
            q,
        )
        tied = [k for k, v in s.items() if v == max(s.values())]
        first.append(max(tied))
        gap.append(s[now] - s[old])
        ties.append(len(tied) > 1)
        tie_min.append(tied == [y])
        tie_max.append(y in tied)
    c, p = first
    hit = int(now == c and old == p)
    return {
        "current": int(c == now),
        "previous": int(p == old),
        "both": hit,
        "same": int(c == p),
        "missed_change": int(c != p) - hit,
        "earlier_twice": int(c == p == old),
        "later_twice": int(c == p == now),
        "higher_margin": int(gap[0] > gap[1]),
        "higher_when_earlier_twice": int(c == p == old and gap[0] > gap[1]),
        "tied_questions": sum(ties),
        "min_both": int(all(tie_min)),
        "max_both": int(all(tie_max)),
        "first_now": roles[c],
        "first_before": roles[p],
        "current_gap": gap[0],
        "previous_gap": gap[1],
    }


def analyze_pairs(original, matched, dest, subset=None):
    key = load_key()
    meta = read_json(HERE / "metadata.json")
    spec = read_json(HERE / "targets.json")
    mod = variations(key)
    with open(HERE / "concerns.csv", encoding="utf-8") as f:
        flagged = {row["query_id"] for row in csv.DictReader(f)}
    check(len(flagged) == 9, "Review count")
    all_original = {q["id"] for a in key["accounts"] for q in a["questions"]}
    all_matched = {v[0] for v in mod.values()}
    check(len(all_original) == len(all_matched) == 360, "Query mapping")
    rows = []
    summary = []
    picks = []
    for k in subset or spec:
        raw, _ = unpack(original, k, meta[k])
        extra, metrics = unpack(matched, k, meta[k])
        check(set(raw) == all_original and set(extra) == all_matched, k)
        check("diagnostic" not in read_json(original / k / "scores.json"), k)
        check(read_json(matched / k / "scores.json")["diagnostic"] == "matched-prefix-v1", k)
        total = 0
        for a in key["accounts"]:
            q = [v["id"] for v in a["questions"]]
            enabled = int(flagged.isdisjoint(q))
            variants = [mod[r][0] for r in q]
            for code in q:
                mid, _text, target = mod[code]
                actual = extra[mid]
                winner = max(actual, key=lambda n: (actual[n], n))
                check(target in a["ids"] and mid not in raw, "Inconsistent variant")
                total += int(winner == target)
                picks.append(
                    {
                        "system": k,
                        "account": q[0],
                        "variant": mid,
                        "answer": target,
                        "picked": winner,
                    }
                )
            base = pair(a, raw, q[:2])
            for condition, values in [
                ("original", base),
                ("current_previous", pair(a, extra, variants[:2])),
                ("now_before", pair(a, extra, variants[2:])),
            ]:
                rows.append(
                    dict(
                        system=k,
                        account=q[0],
                        area=a["area"],
                        variant=condition,
                        unflagged=enabled,
                        **values,
                        gained=int(values["both"] > base["both"]),
                        lost=int(values["both"] < base["both"]),
                    )
                )
        check(
            abs(total / 360 - metrics["hit_rate_at_1"]) < 0.00000501,
            (k, total, metrics["hit_rate_at_1"]),
        )
        for condition in ("original", "current_previous", "now_before"):
            data = [r for r in rows if r["system"] == k and r["variant"] == condition]
            n = len(data)
            clean = [r for r in data if r["unflagged"]]
            check(n == 90 and len(clean) == 81, k)
            agg = {
                name: sum(row[name] for row in data)
                for name in data[0]
                if type(data[0][name]) is int and name != "unflagged"
            }
            check(sum(agg[j] for j in ["both", "same", "missed_change"]) == 90, "Direct outcomes")
            result = dict(
                system=k,
                variant=condition,
                **agg,
                unflagged_both=sum(r["both"] for r in clean),
                unflagged_same=sum(r["same"] for r in clean),
            )
            summary.append(result)
            if condition == "original":
                count = result["both"]
            else:
                check(result["both"] - count == result["gained"] - result["lost"], k)
        print(k, *(f"{s['both']}/90" for s in summary[-3:]), "margin", summary[-3]["higher_margin"])
    dest.mkdir(exist_ok=True, parents=True)
    table(dest / "contrasts.csv", summary)
    table(dest / "contrast-accounts.csv", rows)
    table(dest / "probe-choices.csv", picks)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, default=HERE / "recorded")
    p.add_argument("--matched", type=Path, default=HERE / "probe-recorded")
    p.add_argument("--out", type=Path, default=HERE / "analysis")
    p.add_argument("systems", nargs="*")
    opt = p.parse_args()
    analyze_pairs(opt.input, opt.matched, opt.out, opt.systems)
