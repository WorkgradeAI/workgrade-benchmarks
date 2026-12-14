"""Re-run the public Workgrade experiment and optionally the matched wording variants."""

import argparse
import hashlib
import json
import math
import random
import time
from contextlib import nullcontext
from importlib.metadata import version
from pathlib import Path as P

import mteb
import numpy as np
import torch

HERE = P(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--out", type=P, required=True, help="Destination for fresh scores")
parser.add_argument(
    "--probe", action="store_true", help="Generate the separate matched wording diagnostic"
)
parser.add_argument("systems", nargs="*", help="System keys from targets.json. Omit for all.")
parser.add_argument(
    "--trace-inputs", action="store_true", help="Record tokenizer examples and parameter counts"
)
args = parser.parse_args()
if args.probe and args.trace_inputs:
    parser.error("The input audit compares against original runs. Omit --probe.")
meta = json.loads((HERE / "metadata.json").read_text())
spec = json.loads((HERE / "targets.json").read_text())
revision = "d4cb9e5cb402d1cd0ffcb17acf622f96d9245848"
source = "Cryptojim/workgrade-note-reranking"
out = args.out.resolve()
if args.systems and any(k not in spec for k in args.systems):
    parser.error("System keys: " + ", ".join(spec))
if not __debug__:
    raise RuntimeError("Keep Python assertions enabled when generating scores.")
torch.set_num_threads(3)
torch.set_num_interop_threads(1)
print("MTEB", version("mteb"), "torch", version("torch"), "output", out.name, flush=True)
task = mteb.get_task("WorkgradeNoteReranking")
assert task.metadata.dataset == {"path": source, "revision": revision}
task.load_data()
ds = task.dataset["default"]["test"]
key = json.loads((HERE / "../choices.json").read_text())
queries = {r["id"]: r["text"] for a in key["accounts"] for r in a["questions"]}
notes = {i: s for a in key["accounts"] for i, s in zip(a["ids"], a["notes"], strict=True)}
for name, expected in (("queries", queries), ("corpus", notes)):
    assert len(expected) == len(ds[name]) == 360
    assert dict(zip(ds[name]["id"], ds[name]["text"], strict=True)) == expected, name
assert len(ds["top_ranked"]) == len(ds["relevant_docs"]) == 360
for a in key["accounts"]:
    for q in a["questions"]:
        assert ds["top_ranked"][q["id"]] == a["ids"]
        assert ds["relevant_docs"][q["id"]] == {a["ids"][q["key"]]: 1}
print("DATA OK", revision, flush=True)

if args.probe:
    from probe import replace_in_memory

    queries = replace_in_memory(key, ds)
    assert (
        set(ds["top_ranked"])
        == set(queries)
        == set(task.dataset["default"]["test"]["queries"]["id"])
    )
    print("MATCHED WORDING ONLY", len(queries), flush=True)


def weights(k, m):
    from huggingface_hub import hf_hub_download

    proof = json.loads((HERE / "weights" / (k + ".json")).read_text())
    assert (
        proof["name"] == m["name"]
        and proof["revision"] == m["revision"]
        and len(proof["files"]) > 0
    )
    for name, f in proof["files"].items():
        path = P(hf_hub_download(m["name"], revision=m["revision"], filename=name, token=False))
        assert path.stat().st_size == f["size"], name
        with path.open("rb") as handle:
            assert hashlib.file_digest(handle, "sha256").hexdigest() == f["sha256"], name


def run(k):
    import gc
    from traceback import print_exc

    m = meta[k]
    assert spec[k] == m["name"]
    assert mteb.get_model_meta(m["name"]).revision == m["revision"]
    dest = out / k
    if dest.exists() and any(dest.iterdir()):
        raise FileExistsError(f"Please use a fresh location for {dest}.")
    dest.mkdir(exist_ok=True, parents=True)
    if not m["name"].startswith("mteb/"):
        weights(k, m)
    start = time.monotonic()
    random.seed(42)
    torch.manual_seed(42)
    np.random.seed(42)
    batch = 16 if k in ("qwen-rerank", "bge-rerank", "qwen-embed") else 32
    print("START", k, m["name"], flush=True)
    try:
        if k in ("bge-rerank", "qwen-rerank"):
            # Pin the tokenizer as well as the model. Use float32 weights on CPU.
            from huggingface_hub import snapshot_download

            local = snapshot_download(m["name"], revision=m["revision"], local_files_only=True)
            assert P(local).name == m["revision"]
            if k == "bge-rerank":
                from mteb.models.sentence_transformer_wrapper import CrossEncoderWrapper

                obj = CrossEncoderWrapper(
                    local,
                    device="cpu",
                    model_kwargs={"dtype": torch.float32},
                    local_files_only=True,
                )
            else:
                from mteb.models.model_implementations.qwen3_reranker import (
                    Qwen3RerankerWrapper,
                )

                obj = Qwen3RerankerWrapper(
                    local, device="cpu", dtype=torch.float32, local_files_only=True
                )
            obj.mteb_model_meta = mteb.get_model_meta(m["name"])
        else:
            obj = mteb.get_model(
                m["name"],
                revision=m["revision"],
                **({} if m["name"].startswith("mteb/") else {"device": "cpu"}),
            )
        assert obj.mteb_model_meta.revision == m["revision"]
        if k == "msmarco":
            # Some local float32 matrix operations gave nonfinite logits.
            # Keep the released weights, scoring in double precision on CPU.
            obj.model.double()
            assert next(obj.model.parameters()).dtype == torch.float64
        print("LOADED", k, type(obj).__name__, flush=True)
        capture = nullcontext(None)
        if args.trace_inputs:
            from trace_inputs import trace

            capture = trace(k, obj, queries, notes)
        with capture as details:
            metrics = task.evaluate(
                obj, encode_kwargs={"batch_size": batch}, prediction_folder=dest
            )["default"]
        p = dest / "WorkgradeNoteReranking_predictions.json"
        if details is not None:
            details["prediction_match"] = (
                p.read_bytes() == (HERE / "recorded" / k / p.name).read_bytes()
            )
            (dest / "details.json").write_text(json.dumps(details, indent=2) + "\n")
        pred = json.loads(p.read_text())
        scores = pred["default"]["test"]
        assert set(scores) == set(queries)
        for qid, values in scores.items():
            assert set(values) == set(ds["top_ranked"][qid])
            if not all(math.isfinite(v) for v in values.values()):
                raise ValueError(f"Nonfinite score for {qid}. Discard this run.")
        if not m["name"].startswith("mteb/"):
            assert len({v for row in scores.values() for v in row.values()}) > 1
        assert math.isfinite(metrics["hit_rate_at_1"])
        record = {
            "id": k,
            "model": m["name"],
            "revision": m["revision"],
            "data": revision,
            "adapter": type(obj).__name__,
            "batch_size_requested": batch,
            "device": "cpu",
            "predictions_sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
            "software": {
                v: version(v)
                for v in (
                    "mteb",
                    "torch",
                    "transformers",
                    "sentence-transformers",
                    "bm25s",
                    "numpy",
                    "datasets",
                    "pytrec-eval-terrier",
                )
            },
            "metrics": {
                name: float(v)
                for name, v in metrics.items()
                if isinstance(v, (int, float, np.number)) and np.isfinite(v)
            },
        }
        if args.probe:
            record["diagnostic"] = "matched-prefix-v1"
        (dest / "scores.json").write_text(
            json.dumps(record, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
        )
        print("FINISH", k, "seconds", round(time.monotonic() - start, 2), flush=True)
    except Exception as e:
        print("ERROR", k, type(e).__name__, str(e)[:202], flush=True)
        print_exc()
        raise
    finally:
        gc.collect()


for k in args.systems or spec:
    run(k)
