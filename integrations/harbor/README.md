# Workgrade on Harbor

A later approval can change how much to buy. A withdrawal can make the right decision to ask for help. This adapter turns [the changing-instructions study](../../studies/record-changes/) into five runnable tasks for the [Harbor evaluation framework](https://harborframework.com/).

[Inspect one missed order](https://workgrade.org/research/?test=repeat&industry=manufacturing_logistics&model=gpt-5.6-luna&slot=history&utm_source=github&utm_medium=referral&utm_campaign=harbor#order) · [Explore the published decisions](https://huggingface.co/datasets/Cryptojim/workgrade-record-changes) · [Check the signed source](../../studies/record-changes/check.mjs)

## What a run tests

Every task presents the same 15 fictional jobs. The records change across five conditions.

| Condition | Decision to make |
| --- | --- |
| Single | Use one approved record to calculate an amount and choose an action. |
| History | Ignore drafts, changes for other accounts and future approvals. |
| Reverse | Find the same approval with the records in reverse order. |
| Update | Check whether a different record applies after the dates change. |
| Exceptions | Recognize an absent or withdrawn approval and ask for help. |

An agent reads `/app/orders.txt` and writes one object to `/app/answer.json`. Each order requires the exact record, integer amount and action. When approval is missing, the correct row is `["none", null, "ask"]`. One wrong field loses that order's point. An extra job identifier, a repeated JSON key or an unreadable response loses all 15. Each task returns the fraction correct and records the 15 decisions in `verifier/orders.json`.

[Inspect all 435 pairs](https://openenv.workgrade.org/changes/) · [Report and scoring correction](https://workgrade.org/reports/when-the-records-change/?utm_source=github&utm_medium=referral&utm_campaign=records)

## Download the published tasks

[Harbor Hub](https://hub.harborframework.com/orgs/workgrade/datasets/changing-instructions/latest/readme) hosts all five tasks. [Three runs with NeMo Gym](../nemo-gym/) show how a file edit can change the grade. With Harbor 0.28.0 and Docker installed, run the reference solution directly from the registry.

```sh
harbor run -d workgrade/changing-instructions@3 -a oracle -e docker -n 1
```

Harbor Hub calls revision 3 **2.1.0**. The Workgrade tag for that same revision is `v1.0.2`. Repeated JSON keys invalidate the entire response. The two earlier revisions could keep the last value instead. We replayed all 205 published answers through the updated verifier. All 3,075 grades matched.

In revision 1, Docker could reuse another condition's input when building from the registry. Three different input files had the same name, length and archive timestamp. Revision 2 names each source file by its content hash and verifies the bytes inside the image. Please rerun any revision 1 experiments. The signed text-only study is unchanged.

## Run locally

Use Python 3.12, Node.js 22 or newer and a running Docker engine. Start at the repository root. The example uses [uv](https://docs.astral.sh/uv/). Installation and the first image pull require internet access. The reference and empty runs use no model service.

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python harbor==0.28.0
.venv/bin/python -B -m unittest discover -s integrations/harbor
.venv/bin/python -B integrations/harbor/build.py ./order-tasks
.venv/bin/python -B integrations/harbor/check_images.py ./order-tasks
.venv/bin/harbor run -p ./order-tasks -a oracle -e docker -n 1
.venv/bin/harbor run -p ./order-tasks -a nop -e docker -n 1
```

Expect five rewards of 1.0 for the reference and five of 0.0 for the empty run. Check for zero exceptions in each. These checks verify the setup. They say nothing about model performance.

[The builder](build.py) creates a fresh directory, verifies the original signature and hashes, and replays all 205 returned calls against the [verifier](verify.py). The five missing responses have no grades. The [image check](check_images.py) gives the inputs identical timestamps and checks each copy inside Docker against the original prompt. The [reference](reference.py) selects records from each text file and applies the formulas in the 15 briefs. All 75 results have to match the original answer keys. Only the briefs and records enter the agent's image. Harbor supplies the test files separately.

## Interpret new runs

The original study sent text directly to models. The Harbor edition gives an agent a terminal, a local file and a place to write an answer. It includes each distinct condition once. The original also repeated the full history twice. A single run here cannot measure repeatability. The 75 decisions cover 15 related jobs. The retrieval pilot and the [72 development cases](https://huggingface.co/datasets/Cryptojim/workgrade) are separate.

Report the dataset revision, model, agent, effort, tool access, attempts, scores by condition and any missing runs. Keep these file-based results separate from the [published text-only results](https://workgrade.org/results/?study=records&utm_source=github&utm_medium=referral&utm_campaign=harbor).

Please credit Workgrade Benchmarks (workgrade.org) by Utlyze. All records are fictional.

The five synthetic prompts and answer keys are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Credit Workgrade Benchmarks by Utlyze](https://github.com/WorkgradeAI/workgrade-benchmarks/blob/main/LICENSE-DATASET), link to the license and describe any changes. Raw model replies and code are outside this data grant.
