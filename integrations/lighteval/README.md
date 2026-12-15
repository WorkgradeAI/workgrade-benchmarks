# Can a language model tell which customer note applies?

A hotel guest once preferred an upper floor and later asked for garden level. For **“Latest room floor preference”** the garden-level note is right. For **“Preferred room height on the first visit”** the upper-floor note is right. The four options stay the same.

[Try that account](https://openenv.workgrade.org/notes/?q=eed63e86c10e8be930bf&utm_source=github&utm_medium=referral&utm_campaign=lighteval#exercise) · [See the study](https://workgrade.org/reports/paired-reranking/?utm_source=github&utm_medium=referral&utm_campaign=lighteval) · [Get the public questions](https://huggingface.co/datasets/Cryptojim/workgrade-note-reranking/tree/3ef1e13efd08fc08981eaeb9c94b4040ee4bc5fa)

This [LightEval custom task](https://huggingface.co/docs/lighteval/adding-a-custom-task) asks 360 questions about 90 fictional accounts. Each question stands alone. Each of the four notes is correct once per account. The guest example was chosen after looking at the results.

## Check the scoring before running a model

Start in the root of this repository with Python 3.12. The first run downloads packages, tokenizer resources and public test tables. The replay needs no model, paid service or API key.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r integrations/lighteval/requirements.txt
python integrations/lighteval/check.py
```

The check loads `workgrade_notes|0` through LightEval and compares all 3,960 saved first choices from [the study](../../studies/note-reranking/paper/). It checks the text and order of all four notes, each answer, ties and the counts for each kind of question. LightEval may warn that only a test split exists. The task rejects worked examples because they could give away a test answer.

| Saved system | All questions | Current request | Both time periods correct | Ties for first |
|---|---:|---:|---:|---:|
| First note every time | 90/360 | 26/90 | 0/90 | 0 |
| BM25 | 307/360 | 46/90 | 39/90 | 4 |
| BGE Small | 317/360 | 57/90 | 50/90 | 0 |

These are replays of saved rankings. A language model choosing among four letters gets a different input from a search model scoring each note. Report the two methods separately.

## Test a local model

Use a local Transformers model that can score the four answer continuations. Set `MODEL_PATH` to the directory containing its configuration, weights and tokenizer. The model sees the request and four notes in the published order, with no worked examples. The scorer keeps the answer key and tie order.

```sh
python integrations/lighteval/run_local.py "${MODEL_PATH:?Set MODEL_PATH to a local model directory}"
```

The [runner](run_local.py) invokes `lighteval accelerate` with `workgrade_notes|0` on the CPU. It scores one request at a time in float32 and prints the totals. Each run gets a new folder under `note-results` and a temporary prediction cache. The runner uses a temporary symbolic link so it can read models from read-only storage. Your system must support directory symlinks.

LightEval 0.13.0 can write predictions inside a model folder when given an absolute model path. It can also select the GPU despite `device=cpu`. The runner supplies a relative model name and sets `ACCELERATE_USE_CPU=true` only for its own process.

`acc` is the fraction of 360 requests with the right note first. `top_tie_rate` is the fraction with an exact tie for the highest score. The scoring function uses the largest note identifier among tied options, following the [report’s scoring rule](../../studies/note-reranking/paper/ANALYSIS.md). Picking the first displayed option in a tie would change the saved BM25 result from 307 to 306.

To recheck how often the model got **both** time periods right, pass the saved directory to the reader. If you have several runs, use the specific subfolder the runner printed.

```sh
python integrations/lighteval/pairs.py note-results
```

The reader needs one complete set of 360 responses. It uses the recorded grades so rounding in an exported file cannot introduce new ties. Keep the details file local. It includes the prompts and reference answers.

Report the model and revision, the zero-shot letter-scoring setup, the tie count, the overall score and the paired score. Include the **current** score separately. For example, BGE Small answered 317 of 360 questions correctly, but only 57 of 90 about the current request. The reader also shows earlier, related and administrative questions.

The four questions about one account share the same notes. For uncertainty estimates, resample complete accounts together. LightEval’s per-question standard error treats those questions as independent.

## Scope and credit

This checks whether the model can select a supplied note. It says nothing about finding the four candidates in a larger database, completing a job or remembering information across conversations. The questions are public and the labels are synthetic. The [study limitations](../../studies/note-reranking/paper/STUDY.md) cover shortcuts and ambiguous cases.

Workgrade Benchmarks by Utlyze. The adapter uses the repository’s [MIT license](../../LICENSE). The [question and answer data](https://huggingface.co/datasets/Cryptojim/workgrade-note-reranking) are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The adapter formats them as letter choices.
