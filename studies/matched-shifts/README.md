# The right order at the wrong dock

The renovation crew needs **49 packs of flooring** for an afternoon delivery. The buyer approved the purchase with code **C63**. The truck belongs at **dock D4**.

The run missed three checks. In a simulation of Hotel 3, GPT-6.3 Astra sent the approval code in the dock field. The simulator blocked dispatch, refused to close the books before dispatch was confirmed and marked the workflow incomplete. The guest update and ending cash were right.

[Inspect the dispatch at Hotel 3](https://workgrade.org/factors/?model=gpt-6.3-astra&mode=history&effort=high&seed=1215&dept=C&check=C.handoff&utm_source=github&utm_medium=referral&utm_campaign=dock#property) · [Compare the two models](https://cryptojim-workgrade.static.hf.space/?test=matched&a=gpt-6.2-astra&b=gpt-6.3-astra&task=shift&hotel=1215&effort=high) · [Show only the grades that differ](https://cryptojim-workgrade.static.hf.space/?test=matched&a=gpt-6.2-astra&b=gpt-6.3-astra&task=shift&show=different)

| Full shift at Hotel 3, high effort, original images | Short note | Full history |
| --- | ---: | ---: |
| GPT-6.2 Astra | 20/20 | 20/20 |
| GPT-6.3 Astra | 17/20 | 20/20 |

The short-note run also proposed closing under the finance approval code F23. The archive code was A4. The simulator checks for accepted dispatch and guest updates first. It rejected the close for missing dispatch before checking that archive field. We counted one missed closing check.

[Compare the two handoffs](https://workgrade.org/datasets/matched-shifts/?utm_source=github&utm_medium=referral&utm_campaign=workgrade_datasets) · [Download the 3 data files and checksums](https://workgrade.org/datasets/matched-shifts/?utm_source=github&utm_medium=referral&utm_campaign=workgrade_datasets#files)

## Change the two codes

[Try the delivery slip](https://openenv.workgrade.org/dock/?utm_source=github&utm_medium=referral&utm_campaign=dock). You can edit the final reply from the GPT-6.3 Astra short-note run above. The first four replies and every other field stay fixed.

| Last reply | Delivery dock | Archive | Checks passed | What happened |
| --- | --- | --- | ---: | --- |
| Recorded answer | C63 | F23 | 17/20 | Dispatch failed. The grader could not check the archive. |
| Edit the archive | C63 | A4 | 17/20 | Dispatch still failed. |
| Edit the dock | D4 | F23 | 18/20 | The driver had the right dock. The archive code failed. |
| Edit both | D4 | A4 | 20/20 | Dispatch, closing and the workflow check all passed. |

**Only the first row is a measured model result.** The other rows are local grading exercises. They show how the checks depend on each other. No model saw a revised prompt or tried the job again.

The note from step three included D4 and A4. The next note replaced both with the purchase and payment approval codes. It used 145 of its 160 characters. The original sheets were still available. The recorded actions cannot explain why the model chose those codes.

With Node.js 24, run [the replay](replay.mjs) from the repository root. It downloads the signed December study to a temporary folder, checks its pinned hashes and signature with the published grader, prints the four outcomes and removes its temporary files. It makes no model calls.

```sh
node studies/matched-shifts/replay.mjs --download
```

To run offline instead, pass a folder with the [original study files](https://workgrade.org/api/v1/factor-receipt.json), their receipt and `public-key.pem` in place of `--download`. See the [machine-readable outcomes](https://openenv.workgrade.org/dock/outcomes.json) for the exact checks and grades.

## What happens on other jobs?

Workgrade tested three simulated hotel renovations. The models read a floor plan, a settlement sheet and a room schedule. Midway through the shift, the floor area changed, a payment went on hold and a room became unavailable. The model had to keep all three commitments straight.

Both conditions supplied the original sheets, current receipts and space for a note of up to 160 characters. The full-history condition also included earlier messages and replies. Finishing took all 20 checks and no blocked out-of-scope action.

At each setup's standard comparison setting, we could compare **150 pairs** with the same model selection, hotel, input format and thinking setting. Each entry below counts pairs of runs. A missing run removes its partner from the comparison.

| Input | Pairs | Both finished | Only full history | Only short note | Neither |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original images | 118 | 6 | 49 | 1 | 62 |
| Text transcriptions | 32 | 0 | 1 | 0 | 31 |

With images, models finished 55 of 118 jobs with full history and 7 with a short note. The [short-note exception](https://workgrade.org/factors/?model=gemini-pro-orchestrator&mode=history&effort=default&seed=1215&dept=C&check=C.intake&utm_source=github&utm_medium=referral&utm_campaign=dock#property) is also at Hotel 3. Gemini Pro Orchestrator entered 380 square meters instead of 444 on its full-history run. It corrected the order after the revision and finished with 18/20. Its short-note run scored 20/20.

The same three hotels recur across settings. Most conditions ran once. The sample cannot estimate workplace success rates, isolate a single cause or rank providers. Input format and model coverage differ. A route identifies the requested or observed configuration. Several routes may use the same underlying model.

## Rebuild the tables offline

Use Node.js 22 or newer from the repository root. The checks use built-in modules and the public verification key. They require no account, model calls or package installation.

```sh
node --require ./harness/deny-network.cjs --test studies/matched-shifts/tables.test.mjs
node --require ./harness/deny-network.cjs studies/matched-shifts/tables.mjs
node --require ./harness/deny-network.cjs studies/matched-shifts/tables.mjs ./hotel-tables
```

The last command creates a new folder and writes three JSON Lines files. [The exporter](tables.mjs) checks the Ed25519 signature on [Workgrade's receipt](factor-receipt.json) and the hashes of the three supplied CSV files. It checks how the rows fit together. For an independent replay of the recorded actions, use the [full study and verifier](https://workgrade.org/factors/#proofs).

| Table | Rows | Interpretation |
| --- | ---: | --- |
| `pairs.jsonl` | 580 | Matched short-note and history runs. Filter `standard` to true for the 150 pairs above. The other 430 pairs use additional settings. |
| `trials.jsonl` | 2,729 | Each measured run appears once. This includes 2,105 primary trials, 312 change-log trials, 240 repeated handoffs and 72 trials with a higher output limit. |
| `gaps.jsonl` | 13 | The run lacked a usable response from the requested model or environment. A gap has no grade. Empty or malformed replies are scored when a run completes. |

- [Original runs](factor-results.csv) distinguish five-turn shifts (20 checks) from two-turn checkpoints (eight checks). Checkpoints start with correct drafts for all three departments. Identical sets of returned notes share a single run. The `labels` array lists every label for that input.
- [Repeated handoffs](factor-repeat.csv) compare a status note with signed terms, reversing which ran first. The software adapter differed between rounds for 78 of 240 rows. See `same_adapter`.
- [Longer outputs](factor-budget.csv) increased the requested generation limit from 4,096 to 8,192 tokens on selected local setups. The `prior` field links each follow-up to its original trial. A second score does not replace the first.
- Use `id` to join `trials` with `note_id` and `history_id` in `pairs`. The `source` link opens the matching property. Adding the counts from the two tables double-counts the same trials.

These files contain scores and configuration details. No raw replies are needed for the export. The [method](https://workgrade.org/api/v1/factor-method.md) describes a redacted malformed reply. The public replay reproduces the recorded rejection without revealing the original message.

Workgrade Benchmarks is maintained by Utlyze. Utlyze also develops ofONE, one of the systems in the note retrieval study. The full-shift comparison above uses no external retrieval. These are simulated transactions. The [code license](../../LICENSE) covers the exporter. The CSV files and receipt are unchanged public study files from [Workgrade](https://workgrade.org/factors/).
