"""Collect input templates and parameter counts without altering model scores."""

from contextlib import contextmanager
from unittest.mock import patch


@contextmanager
def trace(system, obj, queries, notes):
    """Called only in the single-process model runner with --trace-inputs."""
    from transformers import PreTrainedTokenizerBase

    model = getattr(obj, "model", None)
    data = {
        "system": system,
        "adapter": type(obj).__name__,
        "counts": {},
        "examples": {},
        "kw": {},
    }
    if model is not None and hasattr(model, "parameters"):
        for param in model.parameters():
            dtype = str(param.dtype)
            counts = data["counts"]
            counts[dtype] = counts.get(dtype, 0) + param.numel()

    for attr in (
        "k1",
        "b",
        "method",
        "_stemmer_cfg",
        "_stopwords_cfg",
        "prefix",
        "suffix",
        "normalize_embeddings",
        "similarity_fn_name",
        "embed_dim",
        "dimension",
        "_tokenizer_cfg",
    ):
        x = getattr(obj, attr, None)
        if isinstance(x, (int, float, str, bool)):
            data["kw"][attr] = x

    original = PreTrainedTokenizerBase.__call__
    examples = data["examples"]

    def visit(value):
        if isinstance(value, (list, tuple)):
            for part in value[:3]:
                visit(part)
        elif isinstance(value, str) and len(value) <= 1200:
            ident = ""
            for token, values in [("QUERY", queries.values()), ("NOTE", notes.values())]:
                found = next((v for v in values if v in value), None)
                if found is not None:
                    ident += token
                    value = value.replace(found, "{" + token + "}")
            if ident and ident not in examples:
                examples[ident] = value

    def tap(self, *args, **kwargs):
        if len(examples) < 2 and "QUERYNOTE" not in examples:
            visit(args)
            visit(kwargs.get("text"))
            visit(kwargs.get("text_pair"))
        return original(self, *args, **kwargs)

    with patch.object(PreTrainedTokenizerBase, "__call__", tap):
        yield data
