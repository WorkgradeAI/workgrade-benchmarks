"""Recompute MTEB notes results and paired diagnostics. Standard library, Python 3.10+."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REV = "d4cb9e5cb402d1cd0ffcb17acf622f96d9245848"
ROLES = ["current", "previous", "related", "administrative"]
FUNCTION_WORDS = {
    "a",
    "an",
    "the",
    "and",
    "or",
    "of",
    "on",
    "to",
    "for",
    "in",
    "with",
    "from",
    "by",
    "as",
    "at",
    "is",
    "are",
    "was",
    "were",
    "be",
    "been",
    "it",
    "this",
    "that",
    "these",
    "those",
    "its",
    "their",
    "which",
    "what",
    "who",
    "where",
    "when",
    "how",
}


def check(ok, label):
    if not ok:
        raise ValueError(str(label))


def read_json(p):
    def unique(items):
        d = dict(items)
        check(len(d) == len(items), ("duplicate JSON key", p.name))
        return d

    return json.loads(p.read_bytes(), object_pairs_hook=unique)


def put(path, d):
    path.write_text(
        json.dumps(d, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def load_key():
    key = read_json(HERE / "../choices.json")
    check(key["dataset"].endswith(REV) and key["roles"] == ROLES, "Wrong dataset or role order")
    accounts = key["accounts"]
    check(
        len(accounts) == 90 and set(Counter(a["area"] for a in accounts).values()) == {6},
        "Expected 15 areas x 6 accounts",
    )
    for a in accounts:
        check(len(a["notes"]) == len(a["questions"]) == len(a["ids"]) == 4, a["area"])
        check({q["key"] for q in a["questions"]} == set(range(4)), a["ids"])
    for group in [[q[j] for a in accounts for q in a["questions"]] for j in ("id", "text")] + [
        [s for a in accounts for s in a[j]] for j in ("ids", "notes")
    ]:
        check(len(set(group)) == 360, "Duplicate record")
    check(
        all(not text[:1].islower() for a in accounts for text in a["notes"]),
        "Initial lowercase cue in released task",
    )
    return key


def overlap(a, j, remove=True):
    def tokens(t):
        words = set(re.findall("[a-z0-9]+", t.lower()))
        return {w for w in words if len(w) > 1 and w not in FUNCTION_WORDS} if remove else words

    query = tokens(a["questions"][j]["text"])
    own, opposite = (tokens(a["notes"][a["questions"][k]["key"]]) for k in (j, 1 - j))
    return len(query & own) - len(query & opposite)


def unpack(folder, k, meta):
    scores = read_json(folder / k / "scores.json")
    filename = folder / k / "WorkgradeNoteReranking_predictions.json"
    check(
        scores["predictions_sha256"] == hashlib.sha256(filename.read_bytes()).hexdigest(),
        (k, "checksum"),
    )
    check(
        scores["data"] == REV
        and scores["revision"] == meta["revision"]
        and scores["model"] == meta["name"]
        and scores["id"] == k,
        (k, "identity"),
    )
    pred = read_json(filename)
    check(
        pred["mteb_model_meta"]["model_name"] == meta["name"]
        and pred["mteb_model_meta"]["revision"] == meta["revision"],
        (k, "metadata"),
    )
    return pred["default"]["test"], scores["metrics"]


def analyze(records, dest, systems=None):
    key = load_key()
    models = read_json(HERE / "metadata.json")
    specs = read_json(HERE / "targets.json")
    check({k: v["name"] for k, v in models.items()} == specs, "Unexpected model list")
    accounts = key["accounts"]
    {r: i for i, r in enumerate(ROLES)}
    qids = {q["id"] for a in accounts for q in a["questions"]}
    totals = []
    per_account = []
    per_query = []
    tables = {}
    ties = []
    wide = {qid: {"query_id": qid} for qid in sorted(qids)}
    for k in systems or list(specs):
        pred, metrics = unpack(records, k, models[k])
        check(set(pred) == qids, (k, "query set"))
        matrix = [[0] * 4 for _ in range(4)]
        frequency = [0] * 4
        counts = Counter()
        ranks = []
        ndcg = []
        for a in accounts:
            choices = []
            inverse = {q["key"]: j for j, q in enumerate(a["questions"])}
            corrects = []
            for j, q in enumerate(a["questions"]):
                qid = q["id"]
                row = pred[qid]
                check(
                    set(row) == set(a["ids"])
                    and all(type(s) in (int, float) and math.isfinite(s) for s in row.values()),
                    (k, qid, "missing or invalid scores"),
                )
                # TREC breaks equal scores by descending document ID. This matters for BM25.
                ordered = sorted(row, key=lambda doc: (row[doc], doc), reverse=True)
                top = ordered[0]
                chosen = a["ids"].index(top)
                expected = a["ids"][q["key"]]
                tied = [doc for doc in ordered if row[doc] == row[top]]
                if len(tied) > 1:
                    ties.append(
                        {
                            "system": k,
                            "query_id": qid,
                            "n": len(tied),
                            "first": top,
                            "answer": expected,
                            "all": " ".join(tied),
                        }
                    )
                if k in ("minilm", "random", "always-first"):
                    old_index = {"minilm": 0, "random": 1, "always-first": 2}[k]
                    check(
                        chosen == q["picks"][old_index],
                        (k, qid, "differs from earlier first choice"),
                    )
                hit = int(top == expected)
                rank = ordered.index(expected) + 1
                ranks.append(1 / rank)
                ndcg.append(1 / math.log2(rank + 1))
                frequency[chosen] += 1
                picked_role = inverse[chosen]
                matrix[j][picked_role] += 1
                choices.append(picked_role)
                corrects.append(hit)
                counts.update(
                    hits=hit,
                    ties=int(len(tied) > 1),
                    low=int(hit and len(tied) == 1),
                    high=int(expected in tied),
                    input_order=int(max(a["ids"], key=row.get) == expected),
                )
                wide[qid][k] = top
                per_query.append(
                    {
                        "system": k,
                        "account": a["questions"][0]["id"],
                        "area": a["area"],
                        "query_id": qid,
                        "role": ROLES[j],
                        "answer": expected,
                        "picked": top,
                        "selected_role": ROLES[picked_role],
                        "gold_rank": rank,
                        "first_correct": hit,
                        "top_ties": len(tied),
                        "position": chosen + 1,
                        "words_delta": overlap(a, j) if j < 2 else "",
                        "words_all_delta": overlap(a, j, False) if j < 2 else "",
                    }
                )
            same = int(choices[0] == choices[1])
            pair = int(corrects[0] and corrects[1])
            wrongchange = 1 - same - pair
            check(wrongchange >= 0, k)
            all4 = int(all(corrects))
            counts.update(
                same=same,
                both=pair,
                other=wrongchange,
                all4=all4,
                old_twice=int(choices[:2] == [1, 1]),
                current_twice=int(choices[:2] == [0, 0]),
                reversed=int(choices[:2] == [1, 0]),
            )
            per_account.append(
                dict(
                    system=k,
                    account=a["questions"][0]["id"],
                    area=a["area"],
                    hits=sum(corrects),
                    **dict(zip(ROLES, corrects)),
                    both=pair,
                    same=same,
                    changed_without_both=wrongchange,
                    old_when_current=int(choices[0] == 1),
                    all_four=all4,
                    picked_for_current=ROLES[choices[0]],
                    picked_for_previous=ROLES[choices[1]],
                )
            )
        check(
            counts["both"] + counts["same"] + counts["other"] == 90
            and sum(matrix[i][i] for i in range(4)) == counts["hits"],
            k,
        )
        for m, v in [
            ("hit_rate_at_1", counts["hits"] / 360),
            ("ndcg_at_10", sum(ndcg) / 360),
            ("map_at_10", sum(ranks) / 360),
        ]:
            check(abs(metrics[m] - v) < 5.00001e-6, (k, m, metrics[m], v))
        tables[k] = {
            "matrix": matrix,
            "first_position_counts": frequency,
            "ndcg": sum(ndcg) / 360,
            "mean_reciprocal_rank": sum(ranks) / 360,
        }
        result = dict(
            system=k,
            hits=counts["hits"],
            **{r: matrix[j][j] for j, r in enumerate(ROLES)},
            both=counts["both"],
            same=counts["same"],
            changed_without_both=counts["other"],
            old_when_current=matrix[0][1],
            current_when_old=matrix[1][0],
            old_twice=counts["old_twice"],
            current_twice=counts["current_twice"],
            reversed=counts["reversed"],
            all_four=counts["all4"],
            ndcg_at_10=metrics["ndcg_at_10"],
            map_at_10=metrics["map_at_10"],
            ties=counts["ties"],
            min_hits=counts["low"],
            max_hits=counts["high"],
            input_order_hits=counts["input_order"],
        )
        print(
            k,
            *(
                result[m]
                for m in (
                    "hits",
                    *ROLES,
                    "both",
                    "same",
                    "changed_without_both",
                    "old_when_current",
                    "all_four",
                    "ties",
                )
            ),
        )
        totals.append(result)
    dest.mkdir(exist_ok=True, parents=True)
    put(
        dest / "confusions.json",
        {"roles": ROLES, "rows": "requested", "columns": "selected", "systems": tables},
    )
    table(dest / "scores.csv", totals)
    table(dest / "by-account.csv", per_account)
    table(dest / "predictions.csv", per_query)
    table(dest / "first-choices.csv", list(wide.values()))
    if ties:
        table(dest / "ties.csv", ties)
    return totals, per_account, per_query


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "analysis")
    parser.add_argument("--input", type=Path, default=HERE / "recorded")
    parser.add_argument("systems", nargs="*")
    opt = parser.parse_args()
    analyze(opt.input, opt.out, opt.systems)
