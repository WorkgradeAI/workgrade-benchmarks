# Workgrade · Changing instructions

A shop needs to build 24 valves. Each one takes four gaskets. The shop has 57 on hand, and the supplier sells bags of ten. How many bags should the buyer order?

The right answer is **four**. The job needs 96 gaskets. The shop is short 39. Three bags would leave the crew **nine gaskets short**.

The AI also has to find the right approval. One record says five gaskets per valve, but it takes effect after the decision date. Another is a draft. Only the approved count of four applies.

The GPT-5.6 Luna setup at high effort got 14/15, 15/15 and 15/15 on three submissions of the identical full-history prompt. One answer requested three bags. All three found the right approval and chose the local supplier.

[Inspect the order and answer](https://workgrade.org/research/?test=repeat&industry=manufacturing_logistics&model=gpt-5.6-luna&slot=history&utm_source=github&utm_medium=referral&utm_campaign=record_changes#order) · [See the model record](https://workgrade.org/results/?study=records&utm_source=github&utm_medium=referral&utm_campaign=record_changes#model-gpt-5.6-luna)

[Test a text model with LM Evaluation Harness](../../integrations/lm-eval/), [connect a participant through AgentBeats](../../integrations/agentbeats/) or [try a file-based agent in Harbor](../../integrations/harbor/). All three use the same 15 jobs in five conditions. Two local examples show how [an Exgentic agent reported an arrival time](../../integrations/exgentic/) and how [a NeMo Gym agent revised a file](../../integrations/nemo-gym/).

[Walk through all 23 changed decisions](https://openenv.workgrade.org/changes/?utm_source=github&utm_medium=referral&utm_campaign=record_order). The original lists and model replies appear alongside the answer key. Separately, [12 practice trials](https://openenv.workgrade.org/runs/?utm_source=github&utm_medium=referral&utm_campaign=runs) include six single-reply runs in [Inspect AI](https://github.com/WorkgradeAI/workgrade-inspect). [Rebuild both readers](readers/).

[See why reversing five records changed the plan for sending 96 messages](https://workgrade.org/datasets/record-changes/?utm_source=github&utm_medium=referral&utm_campaign=workgrade_datasets) · [Download the 3 data files and checksums](https://workgrade.org/datasets/record-changes/?utm_source=github&utm_medium=referral&utm_campaign=workgrade_datasets#files)

## What the study counted

We tested 30 model configurations. Each prompt bundled 15 fictional work orders. To pass one order, the model had to select the correct record, calculate the amount and take the right action. A missing or withdrawn approval can require the model to ask for help.

| Prompt | Returned calls | Missing calls | Correct decisions | Format failures |
| --- | ---: | ---: | ---: | ---: |
| One record | 30 | 0 | 407 / 450 | 30 |
| Full history | 29 | 1 | 396 / 435 | 15 |
| Reversed order | 29 | 1 | 395 / 435 | 15 |
| Date changed | 29 | 1 | 401 / 435 | 15 |
| Approval exceptions | 30 | 0 | 392 / 450 | 30 |
| Same history again, B | 29 | 1 | 398 / 435 | 15 |
| Same history again, C | 29 | 1 | 397 / 435 | 15 |
| **Total** | **205** | **5** | **2,786 / 3,075** | **135** |

- The five missing calls have no grade. Nine returned calls contained invalid JSON, each costing all 15 decisions. The 135 format failures are already included among incorrect decisions.
- The three history submissions used the same prompt text. The labels identify runs, independent of the order in which they were sent. The protocol rotated the order. Provider caching is unknown.
- Five of the 29 setups with all three history submissions had different total scores across those submissions. Seven of the 435 model and job combinations changed between pass and fail. These are repeated observations on 15 work orders. They do not estimate an error rate for a business.
- Labels identify the requested setup. Some providers did not return a separate model identifier. The score alone cannot establish which underlying model version served a call.

## When one reply changes the comparison

Full history scored 91.03% across the replies we received, just above one record at 90.44%. One setup returned unreadable JSON with a single record and had no recorded reply with full history. It contributed 15 failures to just one side of that comparison.

With the same 29 setups on both sides, **one record scored 407/435 (93.56%) and full history scored 396/435 (91.03%)**. Three setups passed more jobs with one record, two passed more with the full history and 24 tied. These observations cover 15 simulated jobs. The difference cannot tell us that extra records caused a mistake.

[Inspect the eight-minute dispatch decision](https://workgrade.org/research/?test=noise&industry=dynamic-ops&model=qwen4-35b-a3b-obliterated&slot=single&utm_source=github&utm_medium=referral&utm_campaign=matched_decisions#order) · [Run the comparison in Python](compare-records.ipynb) · [Get the Kaggle files](https://www.kaggle.com/datasets/utlyzestudio/workgrade-changing-instructions)

## When the list ran backwards

[Trace the 23 decisions](changes.md) that changed grade when we reversed the same records. The next action changed in ten cases. Compare each with two extra submissions of the original prompt or [download all 23 cases](changed-decisions.csv).

## A wording issue in the packet job

[Would you ship 99 pages or 109?](packet.md) The duplicate count in `law06` can be read two ways. Eleven replies from five setups match the second calculation. The note shows what changes if either answer counts or if we leave that job out. The original grades above still use the published key.

## Reproduce the counts

Use Node.js 22 or newer. From the repository root, run

```sh
node --require ./harness/deny-network.cjs studies/record-changes/check.mjs
```

The [study snapshot](context-study.json) and [signed receipt](research-receipt.json) are byte copies of the public [study](https://workgrade.org/api/v1/context-study.json) and [receipt](https://workgrade.org/api/v1/research-receipt.json). The checker uses the [pinned key](../../results/public-key.pem). It verifies the signature and study digest, recomputes the prompt and answer hashes, and checks the decisions against each task’s expected values. No live model call is needed.

The source also contains a separate retrieval pilot. We excluded that pilot from the table. The receipt covers two additional files from the retrieval study. The checker here verifies the changing-instructions study only. The [research page](https://workgrade.org/research/#evidence) links to the complete verification materials.

Utlyze maintains Workgrade and develops ofONE, which appears in separate retrieval experiments. These changing-instructions calls used text only. Cite Workgrade Benchmarks (workgrade.org), changing-instructions study, December 2026.

## Compare the same jobs in two orders

[Compare all 435 pairs](https://openenv.workgrade.org/changes/) or [download the data](https://openenv.workgrade.org/changes/all-pairs.csv). [Cite version 1.0](https://doi.org/10.5281/zenodo.25171141) · [Report and correction](../../reports/2026-12/). From the repository root, run `node studies/record-changes/pairs.mjs`. This checks the signed snapshot, matches the same setup and job across prompts and counts each change in either direction.

## Try a full reply

[Choose a prompt and check a reply in the browser](https://openenv.workgrade.org/) or [connect OpenEnv or MCP](../../integrations/openenv/). The [Hugging Face Space](https://huggingface.co/spaces/Cryptojim/workgrade_orders) includes the same practice files.

## Run the five original text prompts

Export the five distinct prompts and their answer keys to a new file. From the repository root, run

```sh
node studies/record-changes/prompts.mjs prompts.jsonl
```

Give the model only the `prompt` field in a fresh session without tools. Keep `expected_json` for grading. You can verify the exact UTF-8 text with `prompt_sha256`. To score an answer, import `grade` from [the Python verifier](../../integrations/harbor/verify.py) and pass it the model text and the decoded answer key. The function returns one boolean for each of the 15 jobs. An unknown job ID, duplicate JSON key or invalid JSON loses the entire batch.

A single pass covers 75 decisions across 15 recurring jobs. The original protocol included two extra calls using the full-history prompt. Compare those calls separately. Count a missing call as missing, without a grade. Report the model version, effort, tool access, output limit and per-condition scores.

## Try the file-based version

[Run five conditions with Harbor](../../integrations/harbor/). An agent reads the brief and records from a local file and writes its decisions to disk. That interface differs from the original text prompts, so report new results separately.

## Export the grades

[Browse both tables on Hugging Face](https://huggingface.co/datasets/Cryptojim/workgrade-record-changes).

Use a new directory to build two JSON Lines files from the same signed snapshot. The exporter runs the offline checker before writing the tables.

```sh
node --require ./harness/deny-network.cjs studies/record-changes/tables.mjs workgrade-data
```

Each row of `calls.jsonl` describes one planned setup and condition. The five missing responses have null scores and zero graded decisions. The 3,075 rows of `decisions.jsonl` show which record, quantity and action checks passed for each returned work order. Join the files on `setup` and `condition`. The model identifiers refer to requested configurations. The repeated prompts have the same SHA-256 digest.

## Reuse the public tables

The [five prompts and answer keys, 210 planned call summaries and 3,075 graded decisions](https://huggingface.co/datasets/Cryptojim/workgrade-record-changes) are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [data license](../../LICENSE-DATASET) also covers copies in the practice tools. This grant excludes raw model replies, private logs and code. The [code license](../../LICENSE) is MIT.

Credit **Workgrade Benchmarks by Utlyze, Changing instructions, December 2026**. Link to [Workgrade](https://workgrade.org/research/) and the license, and describe any changes.
