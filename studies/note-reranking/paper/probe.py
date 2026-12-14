"""Controlled wording variants for a separate within-account diagnostic."""

import hashlib
import re

PREFIXES = ("Current", "Previous", "Now", "Before")


def variations(key):
    mapping = {}
    for a in key["accounts"]:
        qs = a["questions"]
        stem = re.sub(r"^(?:Active|Current|Latest) ", "", qs[0]["text"])
        stem = re.sub(r" on file$", "", stem)
        for i, p in enumerate(PREFIXES):
            q = qs[i]["id"]
            text = p + " — " + stem
            label = a["ids"][qs[i % 2]["key"]]
            code = hashlib.sha256(("wording-v1/" + q + "/" + text).encode()).hexdigest()[:20]
            mapping[q] = (code, text, label)
    assert len(mapping) == 360 == len({c for c, _, _ in mapping.values()})
    assert set(mapping).isdisjoint({c for c, _, _ in mapping.values()})
    return mapping


def replace_in_memory(key, ds):
    from datasets import Dataset

    mapping = variations(key)
    top = ds["top_ranked"]
    order = list(ds["queries"]["id"])
    assert set(order) == set(mapping)
    remap = [mapping[q] for q in order]
    ds["queries"] = Dataset.from_list([{"id": c, "text": t} for c, t, _ in remap])
    ds["top_ranked"] = {mapping[q][0]: top[q] for q in order}
    ds["relevant_docs"] = {c: {v: 1} for c, _, v in remap}
    assert len(ds["relevant_docs"]) == len(ds["queries"]) == len(ds["top_ranked"]) == 360
    return {c: t for c, t, _ in remap}
