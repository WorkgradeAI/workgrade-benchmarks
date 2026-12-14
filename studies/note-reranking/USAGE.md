# Test your search system on four customer notes

**Workgrade Benchmarks by Utlyze · December 14, 2026 · 90 fictional accounts**

A driver asks, “Which dock should I use today?” Yesterday's note says east. The new instruction says south. If your system puts the old note first, what happens when the driver asks which dock they used **before** the repairs?

[Try the questions in your browser](https://openenv.workgrade.org/notes/?utm_source=github&utm_medium=referral&utm_campaign=note_reranking) · [Read the study](https://github.com/WorkgradeAI/workgrade-benchmarks/tree/main/studies/note-reranking) · [Open the paired comparison](note-pairs.ipynb)

## Start with the recorded results

Open a terminal in the folder containing this file. The scorer uses Python 3.10 or later and the standard library. You can disconnect from the internet.

```sh
python3 score_notes.py first-choices.csv --all
```

All 1,080 saved choices come from three runs on the same 360 requests. Each account contributes four questions. MiniLM got 298 questions right, including **40 of 90** asking for today's instruction. On 46 of those 90, it picked the previous instruction. On the remaining four, it picked another related fact.

| First note returned | Correct out of 360 | Correct on today's question out of 90 | Both time questions correct out of 90 | All four correct out of 90 |
| --- | ---: | ---: | ---: | ---: |
| all-MiniLM-L6-v2 | 298 | 40 | 33 | 32 |
| Random encoder, recorded run | 90 | 25 | 5 | 0 |
| First candidate in the file | 90 | 26 | 0 | 0 |

The [notebook](note-pairs.ipynb) pairs today's requests with questions about the earlier instruction. MiniLM repeated a note on 49 accounts. It chose the earlier note twice on 42 of those 49. Read the saved output directly, or run the notebook with Jupyter and Matplotlib. You can also run it beside the four [Kaggle CSV files](https://www.kaggle.com/datasets/utlyzestudio/workgrade-customer-note-reranking).

## Test a new system

**1. Export requests.** Use a new filename for each export. In the ZIP, `requests.jsonl` and `sample.csv` are already included.

```sh
python3 score_notes.py --write-inputs my-requests.jsonl
python3 score_notes.py --write-sample my-first-picks.csv --letters
python3 score_notes.py my-first-picks.csv --letters
```

The sample always picks A, so it scores 90/360. It demonstrates the file format. Start a fresh output file when you run a model so a skipped request cannot inherit an example answer.

**2. Rank the choices.** Each line has a `query_id`, a `request` and four `candidates` in A, B, C, D order. Give your system the request and those four texts. Use the IDs in your code to join the results later. Run each question independently. Keep the answer key, stored predictions and information about the account out of the model input.

A minimal example for a function that scores one request against a list of texts follows. Replace `my_search.rank` with your implementation. It should return four numbers in candidate order, with higher numbers indicating a better match.

```python
import csv
import json
import math
from my_search import rank

with open("my-requests.jsonl", encoding="utf-8") as requests, open(
    "my-results.csv", "x", encoding="utf-8", newline=""
) as output:
    writer = csv.writer(output)
    writer.writerow(["query_id", "my_search"])
    for line in requests:
        row = json.loads(line)
        texts = [candidate["text"] for candidate in row["candidates"]]
        scores = list(rank(row["request"], texts))
        if len(scores) != 4 or not all(math.isfinite(s) for s in scores):
            raise ValueError(row["query_id"])
        winner = max(range(4), key=scores.__getitem__)
        writer.writerow([row["query_id"], "ABCD"[winner]])
```

This example breaks ties in favor of the first tied candidate. Document your tie rule and the number of ties. The published MiniLM run had no ties for first.

**3. Score the completed run.**

```sh
python3 score_notes.py my-results.csv --letters
python3 score_notes.py my-results.csv --letters --json > my-scores.json
```

The letter format uses the original A through D order in the [Kaggle questions](https://www.kaggle.com/datasets/utlyzestudio/workgrade-customer-note-reranking). For note IDs instead, save `row["candidates"][winner]["note_id"]` as the second column and omit `--letters`. Use `--column NAME` to score one result column or `--all` to compare several. Each column needs exactly one valid first choice for each of the 360 query IDs. Row order can vary.

## Check your interpretation

- Report today's 90 requests separately. Those are the original requests. We used AI to write the other 270, which ask about the previous instruction, a related fact or an administrative detail. MiniLM found those easier.
- All four questions for one account use the same four notes. Each note is right once. Choosing the same note every time guarantees exactly one right answer for that account. Keep the four questions together when estimating uncertainty.
- A hit means the first result matched the key within four candidates. This test does not measure full-database search, the action an assistant takes, or customer outcomes. The data are public, so training on them affects interpretation.
- Record the model, revision, settings and input order. Include the denominators, the number of times the old instruction came first for today's request and the number of accounts with both time questions right.

## Verify the inputs

```sh
python3 -m unittest -v test_score_notes.py
```

`choices.json` contains the full answer key and the three recorded choices for each request. The scorer checks the text, candidate sets and answers against a fixed fingerprint. Letter scoring and model-input exports also check candidate order. The reference predictions come from `first-choices.csv`. The [rebuild script](https://github.com/WorkgradeAI/workgrade-benchmarks/tree/main/studies/note-reranking#check-all-1080-first-choices) checks the original source material.

Workgrade Benchmarks by Utlyze, *Workgrade Customer Note Reranking* (2026). The 360 questions, notes and answer keys are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit the authors, link to the [dataset](https://huggingface.co/datasets/Cryptojim/workgrade-note-reranking) and license, and identify any changes. The model-input export removes labels and groups the same four candidates with each request. The first choices reproduce the original GitHub study. The GitHub edition of the code is under the [MIT license](https://github.com/WorkgradeAI/workgrade-benchmarks/blob/main/LICENSE). We used AI to assist with the extra questions, testing, analysis and writing.
