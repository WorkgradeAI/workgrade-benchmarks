# When the first choice stays the same

**A paired reranking study on 90 synthetic customer accounts**

Workgrade Benchmarks by Utlyze · December 14, 2026 · Technical report 1.0

[Read the paper](workgrade-note-study.pdf) · [Read as text](STUDY.md) · [Download the replication files](https://github.com/WorkgradeAI/workgrade-benchmarks/releases/download/note-study-2026-12-v1/workgrade-note-study-v1.zip) · [Cite this study](study.bib)

A guest changed their room preference from an upper floor to garden level. Seven of eight trained systems chose the upper-floor note for both the latest preference and the first visit. Can you [pick the latest note](https://openenv.workgrade.org/notes/?q=eed63e86c10e8be930bf&utm_source=github&utm_medium=referral&utm_campaign=note_study#exercise) and then [find the first visit](https://openenv.workgrade.org/notes/?q=e0e498dd07931b6bb0d6&utm_source=github&utm_medium=referral&utm_campaign=note_study#exercise)?

We ran eight trained systems and three baselines on the complete public test split. A correct first choice counts once per request. A successful pair requires the correct note for both the current and earlier requests on the same account. The last two columns in the table come from a separate wording check that uses a common topic with two different time cues. See [why the distinction matters](STUDY.md#one-different-word-four-identical-notes).

| System | First choices /360 | Both /90 | Pair A /90 | Pair B /90 |
| --- | ---: | ---: | ---: | ---: |
| [mteb/baseline-no-reranking](https://github.com/embeddings-benchmark/mteb/tree/619a766bffedb92816b8cd127df7a6bc10fef60c/mteb/models) | 90 | 0 | 0 | 0 |
| [mteb/baseline-random-encoder](https://github.com/embeddings-benchmark/mteb/tree/619a766bffedb92816b8cd127df7a6bc10fef60c/mteb/models) | 90 | 5 | 11 | 4 |
| [mteb/baseline-bm25s](https://github.com/embeddings-benchmark/mteb/tree/619a766bffedb92816b8cd127df7a6bc10fef60c/mteb/models) | 307 | 39 | 3 | 14 |
| [sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/8b3219a92973c328a8e22fadcfa821b5dc75636a) | 298 | 33 | 10 | 15 |
| [sentence-transformers/all-mpnet-base-v2](https://huggingface.co/sentence-transformers/all-mpnet-base-v2/tree/9a3225965996d404b775526de6dbfe85d3368642) | 302 | 38 | 8 | 12 |
| [intfloat/e5-base-v2](https://huggingface.co/intfloat/e5-base-v2/tree/1c644c92ad3ba1efdad3f1451a637716616a20e8) | 308 | 44 | 18 | 24 |
| [BAAI/bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5/tree/5c38ec7c405ec4b44b94cc5a9bb96e735b38267a) | 317 | 50 | 17 | 19 |
| [Qwen/Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B/tree/b22da495047858cce924d27d76261e96be6febc0) | 302 | 38 | 12 | 15 |
| [cross-encoder/ms-marco-MiniLM-L6-v2](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2/tree/c5ee24cb16019beea0893ab7796b1df96625c6b8) | 296 | 30 | 9 | 12 |
| [BAAI/bge-reranker-v2-m3](https://huggingface.co/BAAI/bge-reranker-v2-m3/tree/953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e) | 304 | 36 | 15 | 22 |
| [Qwen/Qwen3-Reranker-0.6B](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B/tree/6e9e69830b95c52b5fd889b7690dda3329508de3) | 309 | 44 | 26 | 19 |

Pair A uses “Current” and “Previous”. Pair B uses “Now” and “Before”. The original 360 requests are the only ones used in the proposed MTEB task. Both checks rerank the same four notes. They are deliberate stress tests with short prefixes. None of the results estimate how often an AI would complete a real customer request.

## A first-word shortcut

We inspected the results and tried a rule that ignores the request. Choose the only note whose first word ends in a lowercase “s”. If there is no unique choice, take the first note in the supplied list. This gives 61 current answers out of 90, one below the highest current count. The rule gets exactly 90 of 360 overall and zero pairs.

The [account-level check](analysis/word-end.csv) and [results for the two sets of accounts](analysis/cohorts.csv) show why the current score can mislead. The first 24 and the later 66 cover different work areas and use different writing patterns. We cannot isolate the cause of the differences or infer which clues a trained model used.

[Explore each view](https://workgrade.org/datasets/note-reranking/?utm_source=github&utm_medium=referral&utm_campaign=note_study#study) · [See the original study plan](PLAN.md)

## Check the saved scores offline

Unzip the replication files and open the **paper** directory. Leave `choices.json` one level above it. Alternatively use this directory in a checkout of the public repository. The first command uses Python 3.10 or later and only its standard library.

```sh
python3 replay.py
python3 -B test_replay.py
```

It checks the input hashes, reconstructs the order of the four notes, compares the ranks to the recorded evaluator metrics, regenerates the primary and matched-pair tables and checks the saved output. No account, model weights or internet connection is needed. The second command uses temporary copies to check for corrupt runs, such as missing requests, invalid scores or a mix of the two experiments.

To also recompute the 20,000 stratified bootstrap draws, install NumPy in an environment with Python 3.12. The reference interpreter was 3.12.12 on macOS arm64.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install numpy==2.5.5
.venv/bin/python replay.py --intervals
```

## Check a specific number

* [scores.csv](analysis/scores.csv) gives the overall counts, counts by question type, paired outcomes, tie sensitivity and secondary metrics. [first-choices.csv](analysis/first-choices.csv) has one row per original request. The [saved model output](recorded) includes all four scores per request.
* [predictions.csv](analysis/predictions.csv) records the selected and intended note, rank, note position, role and lexical overlap per request. [by-account.csv](analysis/by-account.csv) groups the four decisions by the ID of each account’s current request. [by-area.csv](analysis/by-area.csv) summarizes six accounts per work area.
* [contrasts.csv](analysis/contrasts.csv) and [contrast-accounts.csv](analysis/contrast-accounts.csv) compare the two matched variants with the original wording. [probe.py](probe.py) generates separate identifiers without editing the published questions. [probe-choices.csv](analysis/probe-choices.csv) links each variant to the selected ID and key. The [separate score files](probe-recorded) include the four candidate scores. These variants belong only to the sensitivity analysis.
* [intervals.csv](analysis/intervals.csv) includes the range obtained by removing one work area at a time and results excluding the nine accounts in [concerns.csv](concerns.csv). [paired-differences.csv](analysis/paired-differences.csv) compares each method with MiniLM and BM25 on the same resampled accounts. [overlap.csv](analysis/overlap.csv) includes both definitions of shared words. [ties.csv](analysis/ties.csv) lists the four primary top ties. They all occurred with BM25.
* [second-pass.csv](analysis/second-pass.csv) contains the two SHA-256 digests and counts of score changes for each of the 11 original runs. All pairs of digests matched on the same machine. We store only one copy of each identical prediction file. The matched wording check was run separately.

* [Sensitivity checks](analysis/sensitivity.json) include alternative rank positions for ties, items where just one trained model found both notes, and changes in score gaps after converting each value to log odds. [Additional intervals](analysis/sensitivity-intervals.json) report the point estimate followed by the 2.5th and 97.5th percentiles, all as proportions. The alternative work-area calculation draws 15 whole areas with replacement. The remaining calculations resample within each area.
* [Model settings](inputs.json) show examples of tokenizer inputs from another run, with the request and note text replaced by placeholders. [The inspection script](trace_inputs.py) records these as the scorer runs. Add `--trace-inputs` to the `run_panel.py` command with a fresh output path for the original test. Its additional files tell you whether the new prediction files match byte for byte.

## Run the models again

This optional route uses the internet, public weights and an evaluation library. The weights and tokenizer files referenced in the eight manifests total about 5.9 GB. Allow additional disk space for the dependencies and scores. You can run individual systems.

The [MTEB task source](https://github.com/CryptoJym/mteb/blob/f50cdf0ff409f4a44cb9fbeddc4c8884062ce54b/mteb/tasks/reranking/eng/workgrade_note_reranking.py) is pinned to the revision that produced the predictions. This is a proposed task in a fork. This report does not imply MTEB acceptance. The class points to [one immutable dataset revision](https://huggingface.co/datasets/Cryptojim/workgrade-note-reranking/tree/d4cb9e5cb402d1cd0ffcb17acf622f96d9245848). The runner checks all the requests, notes, candidate lists and keys against [choices.json](../choices.json) before evaluation.

Use Git and the Python 3.12 environment above. Run these commands from this directory. Use new output directories for each run.

```sh
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run_panel.py --out fresh bm25 bge
.venv/bin/python audit.py --input fresh --out check bm25 bge
.venv/bin/python run_panel.py --probe --out variants bm25 bge
.venv/bin/python contrasts.py --input fresh --matched variants --out compare bm25 bge
```

To run all 11 systems, omit the system names. The intervals use all systems together.

```sh
.venv/bin/python run_panel.py --out full
.venv/bin/python run_panel.py --probe --out full-variants
.venv/bin/python diagnostics.py --input full --out full-analysis
.venv/bin/python contrasts.py --input full --matched full-variants --out full-analysis
```

[targets.json](targets.json) maps system names to model identifiers. [metadata.json](metadata.json) pins revisions. [weights](weights) contains sizes and SHA-256 hashes, without any model weights. The runner checks each file before use. Timings and low-order numerical differences can vary by machine. Hit@1 is sensitive to exact ties.

Every call used batch size 32 except BGE Reranker, Qwen3 Embed and Qwen3 Reranker, which requested 16. The CPU runs set Torch to three intra-op threads and one inter-op thread and set the Python, NumPy and Torch seeds to 42. MS MARCO was evaluated in double precision because an initial float32 pass returned nonfinite scores. No invalid predictions from that pass contribute to the results. BGE Reranker used the generic MTEB cross-encoder adapter with the pinned checkpoint. Qwen3 Reranker used its dedicated MTEB adapter. The paper reports these configurations only.

## Provenance and limits

[Study plan](PLAN.md) · [Analysis choices](ANALYSIS.md) · [Matched wording plan](PROBE.md) · [Dataset construction](https://github.com/WorkgradeAI/workgrade-benchmarks/tree/note-study-2026-12-v1/studies/note-reranking#rebuild-the-dataset) · [Checksums](files.sha256)

The original MiniLM, random and first-note results were known when planning this comparison. The matched wording analysis came after the original results. No analysis was preregistered. The tasks use English synthetic records. Labels come from construction and include ambiguous cases. Gemini 4 Neon reviewed the shuffled current and earlier pairs without the answer keys. This supplies an additional AI reading, with no independent human labels. The report describes the observed systems and settings, with no correction for choosing the best observed score.

Workgrade is maintained by Utlyze. This is an author report without external peer review. Codex assisted with dataset construction, evaluation, analysis and writing. Gemini 4 Neon also provided an independent numerical review. The [original benchmark data](https://huggingface.co/datasets/Cryptojim/workgrade-note-reranking) use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Workgrade’s analysis code uses the [repository MIT license](https://github.com/WorkgradeAI/workgrade-benchmarks/blob/main/LICENSE). The MTEB library and model checkpoints have their own licenses.
