"""Write the six Hugging Face data files from rebuild.mjs --json on stdin."""

import json
import sys
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

tables = json.load(sys.stdin)
assert set(tables) == {"queries", "corpus", "qrels", "top_ranked", "current", "additional"}
target = Path(sys.argv[1])
target.mkdir()
for name, rows in tables.items():
    config, split = ("analysis", name) if name in {"current", "additional"} else (name, "test")
    path = target / config / f"{split}.parquet"
    path.parent.mkdir(exist_ok=True)
    table = pa.Table.from_pylist(rows)
    if config == "qrels":
        table = table.cast(pa.schema([
            ("query-id", pa.string()), ("corpus-id", pa.string()), ("score", pa.int32())
        ]))
    pq.write_table(table, path, compression="zstd", use_dictionary=False)
    assert pq.read_table(path).to_pylist() == rows
