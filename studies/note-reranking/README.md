# Which dock is open today?

**Workgrade Benchmarks by Utlyze · December 14, 2026**

A driver needs the active fabrication delivery dock. The search box has room for one customer note. MiniLM put this one first.

> Used the east dock for fabrication drop-offs before the resurfacing work.

Another note in the same group says where to go today.

> Deliveries now use the south dock while the east dock is resurfaced.

[Read the four notes](https://huggingface.co/datasets/Cryptojim/workgrade-note-reranking#files) · [Explore the original customer records study](https://workgrade.org/research/?utm_source=github&utm_medium=referral&utm_campaign=note_reranking#memory)

[Switch between the current and earlier delivery instructions](https://workgrade.org/datasets/note-reranking/?utm_source=github&utm_medium=referral&utm_campaign=workgrade_datasets) · [Download the 6 data files and checksums](https://workgrade.org/datasets/note-reranking/?utm_source=github&utm_medium=referral&utm_campaign=workgrade_datasets#files)

## When the first choice stays the same

A guest originally requested an upper floor. Their new preference is garden level. Seven of eight trained systems put the upper-floor note first for both requests on this account. We selected this example after seeing the results.

The expanded evaluation compares eight trained systems with three baselines. BGE Small got 317 of 360 individual requests right and both the current and earlier note right on 50 of 90 accounts. A rule based on the first word of each note got 61 current requests right without reading them, yet it got zero pairs right.

[Compare the results](https://workgrade.org/datasets/note-reranking/?utm_source=github&utm_medium=referral&utm_campaign=note_study#study) · [Read the paper](paper/STUDY.md) · [Download the PDF](paper/workgrade-note-study.pdf) · [Reproduce the study](paper/)

![Eight trained systems ranked four notes per request. BGE Small got both right on 50 of 90 accounts, E5 Base and Qwen3 Reranker on 44, MPNet and Qwen3 Embed on 38, BGE Reranker on 36, MiniLM on 33 and MS MARCO on 30.](pair-counts.png)

The results below preserve the original three-system comparison. One caveat to the dock example is that the newer note applies to deliveries generally. Only the older record explicitly names fabrication.

## How often did the first note answer the question?

Each of 90 fictional accounts has four notes. We asked four questions about each account, one at a time, using the same four notes in the same order each time. Each note is the answer once. A search system that always chooses the same note for one account gets one of those four questions right.

| What the question asks for | Questions | MiniLM | Random encoder | Keep the original list order |
| --- | ---: | ---: | ---: | ---: |
| Current instruction | 90 | **40** | 25 | 26 |
| Previous instruction | 90 | 79 | 24 | 20 |
| Related subject | 90 | 90 | 19 | 19 |
| Administrative detail | 90 | 89 | 22 | 25 |
| All four groups | 360 | **298** | 90 | 90 |

MiniLM found the right note on 82.8% of all questions and 44.4% of the questions about the current instruction. Of the 50 misses on current instructions, 46 returned the earlier instruction and four returned a related note. No driver received instructions or moved a shipment.

The first 90 questions come from the public [pilot](https://workgrade.org/api/v1/field-evidence.json) and [expansion](https://workgrade.org/api/v1/memory-expansion.json). We used AI to write the [270 additional questions](additional.tsv) from the other notes. Those questions use different wording and were easier for MiniLM. This test measures which note appears first in a short list. It cannot tell us whether an assistant would follow that note or whether a search system would behave the same way on real records.

## Does the answer change when the question changes?

Ask about today's delivery dock, then ask which dock the driver used before the repairs. MiniLM put the same note first for both questions on 49 of 90 accounts. On 42 of those 49, it returned the earlier instruction twice. It got both time questions right on 33 of 90 accounts and all four questions right on 32.

[Try the questions](https://openenv.workgrade.org/notes/?utm_source=github&utm_medium=referral&utm_campaign=note_reranking) · [Run the paired comparison](note-pairs.ipynb) · [Get the CSV files on Kaggle](https://www.kaggle.com/datasets/utlyzestudio/workgrade-customer-note-reranking)

## How many customers are new to the test?

Take four questions about a fictional hotel guest. One asks [which floor the guest wants now](https://openenv.workgrade.org/notes/?q=eed63e86c10e8be930bf&utm_source=github&utm_medium=referral&utm_campaign=customer_split#exercise). Another asks about the first visit. Both show the same four notes.

We set 72 questions aside in two ways. Here is how many of those questions shared notes with the other 288.

| How we picked the 72 questions | Customers in the 72 | Questions with all four notes in the other set | Customers absent from the other set |
| --- | ---: | ---: | ---: |
| Shuffle questions, take 72 | 54 | 72 | 0 |
| Shuffle customers, take 18 with all four questions each | 18 | 0 | 18 |

The table shows one fixed shuffle. For a uniformly random split by question, consider one of the 72 questions we set aside. All three of its siblings have to land in the remaining 71 spots to avoid sharing notes. The chance of overlap for **that question** is 1 − (71/359 × 70/358 × 69/357), or 99.25%.

To reproduce the table, keep [split_example.py](split_example.py) beside [choices.json](choices.json) and run `python3 split_example.py` with Python 3.10 or later. It uses only the standard library.

This is a test design example. We ran no models for it. The [published study](paper/) scored all 360 questions independently. The example tells us nothing about what any model saw during training.

## Score your own results

[Use the browser scorer](https://openenv.workgrade.org/score/?utm_source=github&utm_medium=referral&utm_campaign=note_reranking) to compare up to eight systems in one CSV. Download the 360 questions and the four candidate notes for each one. Record the first choice for every question. Your browser checks the file locally and lets you inspect the misses.

The example file always chooses the first note. It gets 90 of 360 right, including 26 of the 90 requests for the current instruction. Compare your result with those two counts. [Explore the same test on Kaggle](https://www.kaggle.com/datasets/utlyzestudio/workgrade-customer-note-reranking).

[Download the offline kit](https://github.com/WorkgradeAI/workgrade-benchmarks/releases/download/note-reranking-v1/workgrade-note-ranking-v1.zip) or use this directory. With Python 3.10 or later, run these commands from `studies/note-reranking`. The scorer needs no extra packages.

```sh
python3 score_notes.py first-choices.csv --all
python3 score_notes.py --write-inputs my-requests.jsonl
```

The first command replays all three saved runs. The second exports 360 requests and their four candidates without answers. [See how to submit letters or note IDs to the local scorer](USAGE.md) and check your first choices. Keep the [answer key](choices.json) separate from model inputs.

[Try the four choices with LightEval](../../integrations/lighteval/). Use a local language model or check all 3,960 saved first choices. The reader counts how often the model chose both the current and earlier instructions correctly for the same account.

[Use Rankify](RANKIFY.md) to replay the saved choices or test your own search system on the same four notes per question. The adapter preserves the wording of each request and checks the returned note IDs before scoring.

## A shortcut we found

In each of the 66 expansion accounts, the current note alone had a lowercase second word after the account code. A rule that never read the question could use that clue. The newest date also picked out the current note in all 90 accounts.

We removed account codes, dates and role labels from model inputs, capitalized the first visible letter, standardized apostrophes and assigned the order with a hash of the note ID. We kept all 360 notes and all 90 original requests. The questions now rotate which note is correct. Wording can still give clues. Report the current requests separately and keep the four requests from an account together in any uncertainty analysis. These results are separate from the original Workgrade scores.

## Check all 1,080 first choices

From the repository root with Node.js 22 or later, run the following command.

```sh
node studies/note-reranking/rebuild.mjs --download
```

The [script](rebuild.mjs) downloads four public files from workgrade.org. It verifies the pilot signature against the repository key, checks the report and evidence hashes, and checks the expansion against its recorded SHA-256. To work offline, replace `--download` with a directory containing `field-trials-receipt.json`, `field-trials.json`, `field-evidence.json` and `memory-expansion.json`.

The script rebuilds the answer key and counts the hits from [the recorded first choices](first-choices.csv). Each column after `query_id` gives the selected note ID. No model runs in this step. To inspect all six tables, add `--json`.

## Rebuild the dataset

Use Node.js 22 or later, Python 3.12 and PyArrow 26.0.1. Use a new directory name for the output.

```sh
node studies/note-reranking/rebuild.mjs --download --json | python3 studies/note-reranking/write_tables.py rebuilt
```

Compare the six Parquet files with [the published revision](https://huggingface.co/datasets/Cryptojim/workgrade-note-reranking/tree/d4cb9e5cb402d1cd0ffcb17acf622f96d9245848). The files under `analysis` contain labels for checking the breakdown. Feed the system only the question and four candidate texts.

We ran the [MTEB evaluator](https://github.com/embeddings-benchmark/mteb/tree/619a766bffedb92816b8cd127df7a6bc10fef60c) on CPU with batch size 32. We used [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/8b3219a92973c328a8e22fadcfa821b5dc75636a) and revision 2 of `mteb/baseline-random-encoder` and `mteb/baseline-no-reranking`. We counted one hit when the top result matched the key. There were no ties for first. Workgrade ran these tests and prepared this note with AI assistance.

Workgrade Benchmarks by Utlyze, *Workgrade Customer Note Reranking*, 2026. The additional questions and the published dataset are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit Workgrade Benchmarks by Utlyze, link to the dataset and license and note any changes. The [repository license](../../LICENSE) covers the scripts. The original sources and third-party software retain their own licenses.
