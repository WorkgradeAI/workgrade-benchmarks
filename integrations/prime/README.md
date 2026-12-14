# Workgrade · Changing instructions

A shop needs 39 more gaskets. Its approved supplier sells bags of ten. A model found the right approval but ordered three bags. The crew would be nine gaskets short.

Workgrade by Utlyze measures whether a model can follow the current instruction, do the math and act on it. Each prompt contains 15 fictional jobs. A model may need to wait for approval, order supplies or correct an invoice. No real customer records or transactions are involved.

[Inspect the missed order](https://workgrade.org/research/?test=repeat&industry=manufacturing_logistics&model=gpt-5.6-luna&slot=history&utm_source=primeintellect&utm_medium=referral&utm_campaign=records#order) · [Compare models](https://workgrade.org/results/?utm_source=primeintellect&utm_medium=referral&utm_campaign=records) · [Report and scoring correction](https://workgrade.org/reports/when-the-records-change/?utm_source=primeintellect&utm_medium=referral&utm_campaign=records)

## Run a local check

Install the package from the Workgrade repository in a Python 3.12 environment.

```sh
git clone https://github.com/WorkgradeAI/workgrade-benchmarks.git
cd workgrade-benchmarks/integrations/prime
uv venv --python 3.12
uv pip install .
. .venv/bin/activate
vf-validate workgrade-record-changes -n 5 --runtime.type subprocess
```

This loads the [five public prompts](https://huggingface.co/datasets/Cryptojim/workgrade-record-changes/viewer/prompts/test) from a fixed revision and checks their digest. It tests the reference answers and empty replies locally, with no model calls or cloud compute. The reference check should pass in every condition and an empty reply should earn zero. To verify a downloaded copy, add `--taskset.source /path/to/prompts.jsonl`.

## What the test changes

| ID | What the model sees |
| --- | --- |
| `single` | One applicable record per job |
| `history` | Older records and competing instructions |
| `reverse` | The history in reverse order |
| `update` | Different effective dates |
| `exceptions` | Exceptions such as a missing or withdrawn approval |

The evaluator gives one point per job for the correct record, quantity or null, and action together. A wrong or missing row loses its point. Invalid JSON, extra job IDs and duplicate keys invalidate the batch. One outer Markdown code fence is accepted. The task reward is the number right divided by 15. The mean over five complete prompts is the fraction right out of 75. A missing model call has no observed grade.

For a model run using [verifiers v1](https://github.com/PrimeIntellect-ai/verifiers), select `workgrade-record-changes` and report the model, effort, chat template, tools, output limit and task version. The prompts repeat the same jobs under different conditions. These are 15 recurring jobs, so a reader should not treat the 75 decisions as independent business outcomes. The answer key is public for reproducibility. Keep it out of the model input.

The [original study](https://github.com/WorkgradeAI/workgrade-benchmarks/tree/main/studies/record-changes) sent the full history three times per setup to study repeatability. This taskset uses each distinct prompt once. A [Harbor version](https://hub.harborframework.com/orgs/workgrade/datasets/changing-instructions/latest/readme) tests file-based agents. Report file-based and text runs separately.

**Source and credit.** Workgrade Benchmarks by Utlyze, *Changing instructions*, December 2026. The [MIT license](https://github.com/WorkgradeAI/workgrade-benchmarks/blob/main/LICENSE) covers this package’s code. The [public study](https://workgrade.org/api/v1/context-study.json) supplies the unmodified prompts and answer keys. This package includes a loader and grader. It downloads the data separately.

The five synthetic prompts and answer keys are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Credit Workgrade Benchmarks by Utlyze](https://github.com/WorkgradeAI/workgrade-benchmarks/blob/main/LICENSE-DATASET), link to the license and describe any changes. Raw model replies and code are outside this data grant.
