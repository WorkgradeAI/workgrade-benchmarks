# Workgrade Wave 1 on Kaggle

[Open the dataset](https://www.kaggle.com/datasets/utlyzestudio/workgrade-ai-benchmarks-on-simulated-jobs) · [Read the notebook](workgrade-wave1.ipynb) · [Compare measured settings](https://workgrade.org/results/?study=core&utm_source=github&utm_medium=referral&utm_campaign=kaggle)

Should a model release a payment after calculating the right amount? The [example notebook](workgrade-wave1.ipynb) works through a disputed invoice, checks the owner approval requirement, recreates 23 published averages and charts the 11 configurations tested with and without tools. It uses previously published scores and makes no model calls.

## Reproduce the three CSV files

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
