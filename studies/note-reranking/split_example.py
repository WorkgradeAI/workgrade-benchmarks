"""Count repeated customer notes in two example splits. No training or inference."""

import hashlib
import json
from math import comb
from pathlib import Path

SOURCE = "1ef111a6db354190e8693faaed4424e32d55ed97a64e0ff3a55897a69858357c"


def order(identifier):
    """Use a fixed shuffle that anyone can reproduce, without reading answers."""
    return hashlib.sha256(("workgrade-holdout-1/" + identifier).encode()).digest()


def describe(label, rows, held_out):
    rest = {note for q, (_, notes) in rows.items() if q not in held_out for note in notes}
    accounts = {rows[q][0] for q in held_out}
    shared = [len(rest.intersection(rows[q][1])) for q in held_out]
    print(f"{label}: {len(held_out)} questions about {len(accounts)} customers")
    print(f"  All four notes also appear in the other set: {shared.count(4)}")
    print(f"  No notes appear in the other set: {shared.count(0)}")


def main():
    source = Path(__file__).with_name("choices.json").read_bytes()
    if hashlib.sha256(source).hexdigest() != SOURCE:
        raise ValueError("Use choices.json from the same Workgrade study as this script.")
    groups = {}
    rows = {}
    for account in json.loads(source)["accounts"]:
        key = "Workgrade group v1|" + "|".join(sorted(account["ids"]))
        customer = "g_" + hashlib.sha256(key.encode()).hexdigest()[:20]
        groups[customer] = ["q_" + q["id"] for q in account["questions"]]
        for q in groups[customer]:
            rows[q] = customer, account["notes"]

    # Keep 288 questions on one side and 72 on the other in both examples.
    by_question = set(sorted(rows, key=order)[288:])
    by_customer = {q for c in sorted(groups, key=order)[:18] for q in groups[c]}
    describe("Split by question", rows, by_question)
    describe("Split by customer", rows, by_customer)

    # Given one held-out question, all three of its siblings must fall in
    # the remaining 71 of 359 positions to avoid any overlap for this question.
    chance = 1 - comb(71, 3) / comb(359, 3)
    print(f"Chance of overlap per held-out question in a uniform row split: {chance:.2%}")
    print("This illustrates test design. Workgrade scored all 360 questions.")


if __name__ == "__main__":
    main()
