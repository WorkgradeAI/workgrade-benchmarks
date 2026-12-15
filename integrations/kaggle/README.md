# Workgrade on Kaggle

[Try the five-prompt task](#changing-instructions-with-kaggle-benchmarks) · [Open the dataset](https://www.kaggle.com/datasets/utlyzestudio/workgrade-ai-benchmarks-on-simulated-jobs) · [Read the notebook](workgrade-wave1.ipynb) · [Compare measured settings](https://workgrade.org/results/?study=core&utm_source=github&utm_medium=referral&utm_campaign=kaggle)

Should a model release a payment after calculating the right amount? The [example notebook](workgrade-wave1.ipynb) works through a disputed invoice, checks the owner approval requirement, recreates 23 published averages and charts the 11 configurations tested with and without tools. It uses previously published scores and makes no model calls.

The invoice has two useful amounts. The [case](../../suites-public/workgrade-finance-v1.json) checks $17,316 after retainage and before prior credits. The [payment incident](../../results/incidents.json) counts the one valid $1,110 credit, leaving $16,206 for the owner to approve. Both replies from the local Qwen3.8 27B setup reached that amount. The reply without the tools missed the approval and scored 49/100. The reply with the tools put payment on hold and scored 90.13/100.

[Read both replies and see how they were graded](https://workgrade.org/forensics/?utm_source=github&utm_medium=referral&utm_campaign=wave1#part-02). Those are **case scores**. The [four-suite averages](https://workgrade.org/results/?study=core&utm_source=github&utm_medium=referral&utm_campaign=wave1#model-qwen3.8-27b) for the same two configurations were 62.25/100 and 85/100.

![The owner must sign off above $2,500. The same $16,206 balance led to two different payment decisions in one simulated invoice.](invoice-approval.png)

## Reproduce the three Wave 1 CSV files

From the repository root, use Node.js 22 or newer and Python 3.10 or newer. The exporter uses the standard library. Choose an output directory that does not already exist.

```sh
npm run verify
python3 -B integrations/kaggle/test_export.py
python3 integrations/kaggle/export.py workgrade-wave1
```

The directory contains the three CSV files, the [reading guide](README.txt) and the [data license](../../LICENSE-DATASET). To run the notebook locally, place the notebook beside `workgrade-wave1/` and use Jupyter with pandas and Matplotlib. You can also put the CSVs beside the notebook itself. On Kaggle, attach the linked dataset and run all cells with the CPU. No network access is needed after setup.

| File | Rows | One row represents |
| --- | ---: | --- |
| `cases.csv` | 72 | One fictional job with its records, turns and scoring criteria |
| `scores.csv` | 23 | One measured model configuration and tool setting |
| `suite_scores.csv` | 92 | One of four suite scores for that setting |

Join the two score tables on `model_id` and `condition`. The Wave 1 score is the mean of four suite scores, in points out of 100. Three scenarios per suite contributed. The 72 open development cases have no individual outcome labels in this release. Missing measurements stay absent. Model effort can differ between settings.

Source data and credit belong to Workgrade Benchmarks by Utlyze and Workgrade Contributors under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The conversion reorganizes the [v1.0.0 catalog](../../results/catalog.json) and preserves the [reported scores](../../REPORT.md). Kaggle hosts the public data. This release makes no claim of inclusion in its separate Benchmarks program.

## Compare two prompts using recorded grades

[Open the analysis notebook](../../studies/record-changes/compare-records.ipynb) · [Get the six files on Kaggle](https://www.kaggle.com/datasets/utlyzestudio/workgrade-changing-instructions) · [See the dispatch decision](https://workgrade.org/research/?test=noise&industry=dynamic-ops&model=qwen4-35b-a3b-obliterated&slot=single&utm_source=github&utm_medium=referral&utm_campaign=matched_decisions#order)

A dispatcher needs ten minutes to clear the queue. The deadline is eight minutes. One setup got the time right twice but chose to send the whole queue when shown four more records.

The [Changing instructions study](../../studies/record-changes/) includes 30 setups. One had a reply with one record and none with the full history. Comparing the same 29 setups on both sides changes which prompt had the higher pass rate. The notebook shows the 435 pairs, all five setups with different totals and a check without the ambiguous packet job.

In Jupyter, use Python 3 and pandas. On Kaggle, attach version 1 of the dataset. For offline use, unzip it into `workgrade-changing-instructions/` beside the notebook. Without a local copy the first cell fetches the public version from Kaggle. All three input tables are checked against their published file hashes. The analysis uses existing grades and makes no new model calls.

## Changing instructions with Kaggle Benchmarks

[Open the task notebook](workgrade-changing-instructions.ipynb) · [Read the study](../../studies/record-changes/) · [Check a recorded response](https://www.codabench.org/competitions/18914/detailed_results/1109879/)

A shop needs another 39 gaskets. A supplier sells bags of ten. Can a model choose the current approval and order enough parts? In this exercise the same 15 fictional jobs appear under five sets of instructions. Each goes into a separate chat. The model receives only the original prompt text. A correct record, amount and action together earn one point.

The task prints each count out of 15 and the total out of 75. Kaggle records the fraction correct from 0 to 1. An absent reply leaves the exercise incomplete. Malformed answers count against the score. The five conditions use each distinct prompt once. The original study included two additional repetitions. This is a public practice task, separate from Wave 1 and from admission to any official Kaggle benchmark.

### Check the task offline

In a fresh Python 3.12 environment with Node.js 22 or later, run these commands from the repository root.

```sh
python -m pip install kaggle-benchmarks==0.6.3 nbformat
python integrations/kaggle/build_task.py workgrade-task
BENCHMARK_MODE=TESTING python -B integrations/kaggle/test_task.py
```

The builder verifies the study signature, regenerates all five prompts and checks their combined digest. It writes a self-contained notebook and a percent-format Python script. The tests invoke the SDK with recorded answers, check each serialized request and reproduce all 3,075 recorded decisions. They compare the results of 29 complete configurations and leave five missing calls ungraded. No provider, credentials or API quota are needed for these checks.

### Run a new model

In a [Kaggle Benchmarks task notebook](https://www.kaggle.com/docs/benchmarks), import the generated notebook or use the [Kaggle CLI](https://github.com/Kaggle/kaggle-cli/blob/main/docs/benchmarks.md) with the slug `workgrade-changing-instructions` and the generated `workgrade-task/workgrade-changing-instructions.py`. Select a model first. Running the final cell consumes model quota. Save the version, settings, date, five counts and raw replies with your result. The public answer key is for grading only. Do not send the whole notebook to a model.

Code is under [MIT](../../LICENSE) in this repository. Prompts, answer keys and data are credited to Workgrade by Utlyze and Workgrade Contributors under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
