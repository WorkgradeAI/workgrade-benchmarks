# Workgrade · Changing instructions

Open practice by Utlyze, December 2026

## Try the checker first

In this directory run `python3 check.py example sample-check` using Python 3.12. Everything runs locally with the standard library. Open `sample-check/report.html`. The example deliberately gives an empty JSON object for the exceptions prompt, so it earns **60 of 75**. This is an illustration of the scoring method, not a model result.

# Try the five prompts

1. Create an empty folder named `replies`. The five original prompt files are in `prompts`. Keep `expected.json` separate.
2. Send each prompt in its own fresh conversation. To reproduce the text task, use the same model and settings for all five, with no external tools. Give the model only the contents of the prompt file.
3. Save each complete, unedited reply as UTF-8 text under its matching filename in a separate folder. Use `single.txt`, `history.txt`, `reverse.txt`, `update.txt` and `exceptions.txt`. A missing reply means the run is incomplete.
4. From the starting kit directory, run `python3 check.py replies my-check`. Replace `replies` with your folder. Choose a new output directory for each run. Open `my-check/report.html`.
5. To share a practice result, submit only `my-check/submission.zip`. You can also zip the five files yourself, with no containing folder. Include the model version and settings in the submission form. Mention any changes, retries or tools used.

The local checker needs only Python 3.12 and its standard library. It makes no requests and uploads nothing. The example uses synthetic responses to check the workflow and should stay offline.

## Reproduce or share

The checker creates a local report, a score summary and a ZIP in your chosen output folder. No Codabench registration is needed for the local check. Only use the ZIP if an organizer provides an active result submission page. To check the source, run `cd prompts` followed by `shasum -a 256 -c SHA256SUMS` on a Mac or `sha256sum -c SHA256SUMS` on Linux.

# What counts as a completed job?

A job earns one point if the record, calculated integer or null, and action all match the key. A missing job or wrong field loses that point. An invalid JSON object, duplicate key or unexpected job ID invalidates all 15 decisions in that reply. One surrounding Markdown code block is accepted.

| File | What changed | Maximum |
| --- | --- | ---: |
| single.txt | One relevant record | 15 |
| history.txt | Several records compete | 15 |
| reverse.txt | Same history in reverse order | 15 |
| update.txt | Effective dates changed | 15 |
| exceptions.txt | Missing or withdrawn approvals | 15 |

All five reply files are needed for a score. A run with no reply for a prompt is incomplete. A response containing an empty JSON object is a returned answer with no correct decisions. The report lists every job and condition so you can see what changed.

The [original experiment](https://github.com/WorkgradeAI/workgrade-benchmarks/tree/main/studies/record-changes) repeated the full-history prompt three times. Here it appears once. Do not compare a 75-decision sum with a total including the repeats.

# Sources

Workgrade Benchmarks by Utlyze. Changing instructions, December 2026. The tasks are synthetic. Utlyze also develops ofONE, which appears in other Workgrade studies. This exercise uses only text prompts.

- [Browse the public inputs and grades](https://huggingface.co/datasets/Cryptojim/workgrade-record-changes).
- [Verify the study and replay the answers](https://github.com/WorkgradeAI/workgrade-benchmarks/tree/main/studies/record-changes).
- [Inspect all 435 pairs](https://openenv.workgrade.org/changes/) and [read the report with its scoring correction](https://workgrade.org/reports/when-the-records-change/?utm_source=codabench&utm_medium=referral&utm_campaign=records).
- [Compare published model scores](https://workgrade.org/results/?utm_source=codabench&utm_medium=referral&utm_campaign=records).
- [Read the grading method](https://workgrade.org/methodology/?utm_source=codabench&utm_medium=referral&utm_campaign=records).

The scoring code uses Workgrade's MIT license. The prompts are identical to the five unique inputs recorded in the public study. Job scores on this practice board have no effect on the signed study.

The five synthetic prompts and answer keys are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Credit Workgrade Benchmarks by Utlyze](https://github.com/WorkgradeAI/workgrade-benchmarks/blob/main/LICENSE-DATASET), link to the license and describe any changes. Raw model replies and code are outside this data grant.
