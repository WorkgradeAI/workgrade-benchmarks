# Run Workgrade with LM Evaluation Harness

A shop needs 39 more gaskets. The approved supplier sells bags of ten. Can the model find the right approval, order four bags and choose the right next action? Ordering three bags gets the job wrong, even with the right supplier.

This Workgrade task runs from the repository using [LM Evaluation Harness](https://github.com/EleutherAI/lm-evaluation-harness). It uses five original prompts, each containing the same 15 simulated jobs. The first prompt gives one record per job. The others supply a history, reverse the order of the records, change dates or introduce exceptions to approvals.

[See the original orders and scores](https://workgrade.org/research/?utm_source=github&utm_medium=referral&utm_campaign=lm_eval) · [Read the report](../../reports/2026-12/) · [Inspect the five inputs](https://huggingface.co/datasets/Cryptojim/workgrade-record-changes/viewer/prompts/test)

## Test the setup

From a clean checkout with Python 3.12, run these commands in the repository root. The first run downloads the pinned public dataset. No model account or GPU is needed for these checks.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install 'lm-eval==0.4.13'
lm-eval run --include_path integrations/lm-eval --model dummy --tasks workgrade_record_changes --batch_size 1
python integrations/lm-eval/check.py
```

The dummy model returns text that earns zero. The check script verifies the five prompts at the model input, scores the published reference answers at 75/75 and replays the [original study](../../studies/record-changes/). That replay reproduces **2,786 correct decisions out of 3,075** across 205 returned answers. It excludes five calls with no reply. The nine invalid replies count as 135 wrong decisions, already in the denominator. These checks use known answers and do not measure a new model.

The [task definition](workgrade.yaml) pins [the dataset revision](https://huggingface.co/datasets/Cryptojim/workgrade-record-changes/tree/350780ca784ee570de9dfac23ac74f133c89f823). The harness receives the prompt alone. The answer key stays with the [scorer](utils.py). To run the additional scorer tests, install `pytest` and run `python -m pytest integrations/lm-eval/test_orders.py`.

## Measure another model

Keep `--include_path integrations/lm-eval --tasks workgrade_record_changes` and replace the dummy backend with a [configured model](https://github.com/EleutherAI/lm-evaluation-harness/blob/main/docs/interface.md). The task uses zero demonstrations, no tools, greedy decoding and an output budget of 4,096 tokens. Record the model revision, backend, chat template, reasoning settings, context length and actual output limit. If you use a chat template, disclose that it wraps the original text.

`work_order_accuracy` is the fraction of 75 decisions that match. Each job needs the right record, integer amount or null, and action. A missing or incorrect row loses that job. Malformed JSON, duplicate keys or extra job IDs cost the whole batch. One outer Markdown code fence is accepted. Keep any interrupted calls separate from returned answers.

A single run covers 15 recurring jobs in five conditions. It cannot measure repeatability. The original study sent the full history two more times. Report [Harbor](../harbor/) file-based runs and the [Wave 1](../../REPORT.md) scores separately.

Workgrade by Utlyze publishes and maintains this adapter independently. The [upstream proposal](https://github.com/EleutherAI/lm-evaluation-harness/pull/4850) is separate. Credit the [report](../../reports/2026-12/) and [Workgrade](https://workgrade.org/) when sharing results.

The five synthetic prompts and answer keys are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Credit Workgrade Benchmarks by Utlyze](https://github.com/WorkgradeAI/workgrade-benchmarks/blob/main/LICENSE-DATASET), link to the license and describe any changes. Raw model replies and code are outside this data grant.
