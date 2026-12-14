# Where the answers changed

[Compare 12 local trials](https://openenv.workgrade.org/runs/?utm_source=github&utm_medium=referral&utm_campaign=runs) · [Trace 23 changed decisions](https://openenv.workgrade.org/changes/?utm_source=github&utm_medium=referral&utm_campaign=record_order) · [Grade a reply](https://openenv.workgrade.org/)

[A crew arrives at 9:12 a.m.](../dispatch.md) The dispatcher asks for the number of minutes after 8:00. The answer **72** and the choice to rebook together make a useful reply. A model wrote **552** and chose to rebook. That number fits a clock starting at midnight. On the dispatcher's form it would schedule the crew for 5:12 p.m.

## Twelve practice trials

Each run has 15 simulated orders under five conditions. A point requires the right record, number and action together. The first run of each setup is its original example. We kept it and added two repeats.

| Model | How it answered | Trial 1 / 75 | Trial 2 / 75 | Trial 3 / 75 |
| --- | --- | ---: | ---: | ---: |
| Qwen3.8 27B | [Inspect AI](https://github.com/WorkgradeAI/workgrade-inspect/tree/v1.0.0) single reply | 69 | 72 | 70 |
| Qwen3 4B Instruct 2507 | Inspect AI single reply | 0 | 0 | 0 |
| Qwen3.8 27B | [Exgentic](../../../integrations/exgentic/) single reply | 66 | 71 | 66 |
| Qwen3.8 27B | [NeMo Gym](../../../integrations/nemo-gym/) final file | 65 | 68 | 71 |

Inspect's 27B setup got the record and next action right on all 225 decisions. It missed 14 numbers. Ten were times. Four were page counts that also fit a [second reading](../packet.md) of the instructions. Inspect's 4B setup answered 74 of 75 jobs in each trial. It used lowercase record codes throughout. [Accepting lowercase](https://openenv.workgrade.org/runs/?setup=inspect4&trial=1&job=ext15&condition=single#decision) would recover one job per trial.

The 27B trials used Qwen3.8 27B MLX NVFP4 through Ollama. Inspect's 4B trials used a different model, quantization and server. Exgentic added a trailing newline. NeMo Gym let the agent revise a file. For example, a revision replaced a [correct $800 balance](https://openenv.workgrade.org/runs/?setup=nemo&trial=2&job=fin01&condition=update#decision) with a request for help. The trials use a small set of public practice cases. These differences limit direct comparisons and do not establish the effect of any one framework.

[Download the 900 decisions](https://openenv.workgrade.org/runs/decisions.csv). Each row has a source link. A missing job gets no point. In the answer for a job with no applicable approval, the amount is intentionally blank and the model must ask for help. The published trials are separate from the signed research results.

## Record order in the signed study

The [record-order comparison](../changes.md) uses 29 setups with replies for all four lists. Each setup attempts the same 15 jobs. We matched decisions by setup and job, including correct and incorrect answers on both sides. Of 435 pairs, 384 passed both times and 28 failed both times. Twelve lost a point and eleven gained one. The 23 changes included ten different next actions. Five cases changed grade even on identical prompts.

[Download all 435 pairs](https://openenv.workgrade.org/changes/all-pairs.csv) · [Download the 23 changes](../changed-decisions.csv) · [Check the study](../README.md) · [Cite the December report](https://doi.org/10.5281/zenodo.25171141) · [Scoring correction](https://workgrade.org/reports/when-the-records-change/#correction)

## Rebuild and check

Use Node.js 22 or newer. From the repository root, fetch the [Workgrade Inspect release](https://github.com/WorkgradeAI/workgrade-inspect/releases/tag/v1.0.0) or check out the pinned commit. No model or package installation is needed for the two readers.

```sh
git clone --branch v1.0.0 --depth 1 https://github.com/WorkgradeAI/workgrade-inspect.git ../workgrade-inspect
git -C ../workgrade-inspect rev-parse HEAD
```

The commit is `5132bdd85c2dbc12642c32585168d906d7c0ec7d`. The next steps run offline.

```sh
reader=studies/record-changes/readers
node --require ./harness/deny-network.cjs "$reader/build.mjs" build/readers ../workgrade-inspect
node --require ./harness/deny-network.cjs "$reader/check.mjs" build/readers
```

Serve `build/readers` over HTTP with the directory as the root, then visit `/changes/` or `/runs/`. For example, `python3 -m http.server 8000 --bind 127.0.0.1 --directory build/readers`. The Practice link points to the grader at the site root. For a local copy of that page as well, first build the [hosted exercise](../../../integrations/openenv/#reproduce-the-hosted-tools) and then run these commands in place of the two above.

```sh
reader=studies/record-changes/readers
node --require ./harness/deny-network.cjs "$reader/attach.mjs" build/hosted/pages ../workgrade-inspect
node --require ./harness/deny-network.cjs "$reader/check.mjs" build/hosted/pages
```

The builder checks the study signature and the hashes of the released responses. It derives the applicable records, recalculates the 75 answers, scores the final replies and compares the 23 cases with the original download. The separate check reads the generated files and verifies the displayed totals, examples and exceptions. Each report includes structured dataset metadata and direct links to the CSV files. The practice site includes a sitemap and a [plain text guide](https://openenv.workgrade.org/llms.txt). The website loads the data locally in the browser. Selecting a case adds its identifiers to the URL.

Workgrade Benchmarks by Utlyze · [Results and methods](https://workgrade.org/results/)
