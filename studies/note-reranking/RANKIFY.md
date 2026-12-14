# Does a search system change its answer when the question changes?

Ask which dock a driver should use today, then ask which dock was open before repairs. The four notes stay in the same order. A search system that always takes the first note will be right just once in four questions about that customer.

[Try the dock example](https://openenv.workgrade.org/notes/?q=cdb1cf82b164966d724f&set=previous&utm_source=github&utm_medium=referral&utm_campaign=rankify_replay#exercise) · [Check your CSV in a browser](https://openenv.workgrade.org/score/?utm_source=github&utm_medium=referral&utm_campaign=rankify_replay) · [Get the source data](https://huggingface.co/datasets/Cryptojim/workgrade-note-reranking)

## Replay the published first choices

Use this folder with Python 3.12 and [Rankify](https://github.com/DataScienceUIBK/Rankify). The replay needs no model, GPU or network once installed. With Rankify available, run the commands below.

```sh
python rankify_notes.py
python rankify_notes.py --column all-MiniLM-L6-v2
python -m unittest test_score_notes test_rankify_notes
```

If you only want to replay the scores, use a fresh environment. We tested the loader and metric from the [0.1.4 wheel](https://pypi.org/project/rankify/0.1.4/) with these packages. This small installation leaves out Rankify’s model and training dependencies.

```sh
python3.12 -m venv .replay
. .replay/bin/activate
python -m pip install pandas==3.1.2 prettytable==3.19.0 requests==2.34.2 tqdm==4.70.1
python -m pip install --no-deps rankify==0.1.4
python rankify_notes.py
```

Each entry in [first-choices.csv](first-choices.csv) gives the first note chosen for one request. The replay matches the ID to the public key, then passes the selected note to Rankify’s `top_k_accuracy(1, use_reordered=True)`. It compares that percentage with the [independent count](score_notes.py). The saved file has no information about second, third or fourth place.

| Recorded system | First note correct | Correct for today’s instruction |
| --- | ---: | ---: |
| MiniLM | 298 / 360 | 40 / 90 |
| Random encoder | 90 / 360 | 25 / 90 |
| Keep the original order | 90 / 360 | 26 / 90 |

MiniLM returned the **earlier** instruction on 46 of the 90 requests for the current one. These are the same saved first choices used in the [original comparison](https://github.com/WorkgradeAI/workgrade-benchmarks/tree/main/studies/note-reranking). Replaying a score does not run a model.

## Rank the notes yourself

Use an environment with your own Rankify reranker and its dependencies. The code below assumes you have initialized `reranker`. Pass each question and its four texts independently. Keep query and note IDs for joining the results. Leave the answer key and previous choices out of model inputs.

```python
from rankify_notes import documents, save_choices

docs = documents()
reranker.rank(docs)
save_choices(docs, "my-choices.csv")
```

```sh
python rankify_notes.py my-choices.csv
```

Every question needs a complete `reorder_contexts` list with all four original note IDs and texts. The export writes one top choice per question. If the reranker produces no ranking, the adapter reports the problem. The [reference scorer](score_notes.py) can also read a CSV from another tool with `query_id,note_id` columns.

To inspect exactly what goes into the local loader, run `python rankify_notes.py --export requests.json`. This step uses only the Python standard library. It writes 360 unlabeled questions with 1,440 candidate references. All four candidates are already present, so a separate corpus download is unnecessary. Rankify’s local loader can add a question mark to requests. `documents()` restores the original text and checks all four candidates before returning them.

## What the score measures

The task is to put the right note first among four supplied notes. It says nothing about finding those four in a large database or carrying out the instruction. Each of 90 fictional accounts has four questions. The 90 original requests ask for the current instruction. We used AI to write 270 additional requests about the earlier instruction, a related subject and an administrative detail. Each note is correct exactly once. Report the groups separately and keep each account’s four questions together when estimating uncertainty.

The [original records](https://workgrade.org/results/?study=field&utm_source=github&utm_medium=referral&utm_campaign=rankify_replay#customer-notes) exposed a capitalization clue in 66 accounts. This version removes the codes and dates and standardizes the first letter. Wording may still give clues. These scores are separate from the main Workgrade results.

Workgrade Benchmarks by Utlyze created this adapter with AI assistance. Code is MIT licensed. The 360 questions, candidate notes and keys in [the published dataset](https://huggingface.co/datasets/Cryptojim/workgrade-note-reranking) are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This is a local integration maintained by Workgrade.
