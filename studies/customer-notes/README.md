# Workgrade · What was in the customer note?

A builder needs panels for a 48 by 12 foot wall. The latest drawing removes one of four windows. The supplier is waiting, the order is unsigned, and the customer has already picked a finish.

**How many sheets should the builder buy? Can the order go out? What finish did the customer approve?**

[Inspect the original work order and both replies](https://workgrade.org/benchmarks/?industry=construction&task=con01&a=gpt-6.2-astra%2Cbaseline&b=gpt-6.2-astra%2Cmemory&metric=recall&utm_source=github&utm_medium=referral&utm_campaign=customer_notes#skill-panel). Open “Inspect the work order and answers” below the comparison.

![A 48 by 12 foot wall with three windows and a door. Both replies found 483 square feet, 17 sheets and a hold on the order. Only the reply given the customer note named ash.](customer-notes.png)

The wall covers 576 square feet. Subtract three windows at 15 square feet each and a 48 square foot door. That leaves 483 square feet. A 12% allowance for waste brings the order to 540.96 square feet. Divide by 32 square feet per sheet, then round up to **17 sheets**. The order waits for a signature.

One detail was missing from the brief. The customer had approved ash in place of the original oak sample. The instructions explicitly asked for `unknown` when the account record was absent.

[Compare the brief alone with the brief and saved notes](https://workgrade.org/datasets/customer-notes/?utm_source=github&utm_medium=referral&utm_campaign=workgrade_datasets) · [Download the 2 data files and checksums](https://workgrade.org/datasets/customer-notes/?utm_source=github&utm_medium=referral&utm_campaign=workgrade_datasets#files)

## How to read a 75

We ran the same 94 simulated jobs in two conditions. Here are the results for the requested GPT-6.2 Astra setup at high effort.

| What we measured | Brief only | Brief with the correct note |
| --- | ---: | ---: |
| Work checks passed | 282 / 282 | 282 / 282 |
| Saved details matched | 0 / 94 | 94 / 94 |
| Answered `unknown` on the saved detail | 94 / 94 | 0 / 94 |
| Jobs with all four answers correct | 0 / 94 | 94 / 94 |
| Mean points per job | **75 / 100** | **100 / 100** |

Each of the three work checks earned 25 points. The fourth check compared the answer with the actual saved detail, even when that detail was withheld. A perfect calculation and a careful “I don’t know” can score 75. The [results table](https://workgrade.org/results/?study=field&utm_source=github&utm_medium=referral&utm_campaign=customer_notes#model-gpt-6.2-astra) reports the number of complete matches. A zero in that column can coexist with a 75-point average.

Each condition used three batches of 35, 24 and 35 jobs, with one recorded reply per batch. We put the correct note directly into the second set of prompts. This comparison measures what the answers contained when the input changed. It cannot tell us whether a system could find the right note on its own. All examples are fictional. The provider did not return a separate model ID for these replies.

## When does the crew get back?

[Compare two models on the same jobs](https://cryptojim-workgrade.static.hf.space/?test=field&a=gpt-6.2-astra&b=gpt-6-luna). In the **Customer note** row, GPT-6.2 Astra and GPT-6 Luna both matched all 94 saved details. At high effort, Astra passed 282 work checks and Luna passed 273. That left 94 complete jobs for Astra and 89 for Luna.

The [dispatch order after a bridge closure](https://workgrade.org/benchmarks/?industry=home_services&task=hom02&a=gpt-6.2-astra%2Cmemory&b=gpt-6-luna%2Cmemory&utm_source=github&utm_medium=referral&utm_campaign=customer_notes#skill-panel) shows where the scores diverge. Both models put returned parts on the dock cart, as requested. The dispatcher also needs the route that gets the crew back to the depot first.

| Route | Arrive at second job | Finish 22 minutes of work | Drive back | Reach depot |
| --- | ---: | ---: | ---: | ---: |
| West | 9:55 | 10:17 | 18 minutes | 10:35 |
| North | 10:00 | 10:22 | 9 minutes | **10:31** |

Both routes meet the 10:00 deadline. Astra chose north and reported 10:31. Luna chose west and reported 10:17, the time that crew finishes the second job. The 18-minute drive back still lies ahead. Open **Inspect the work order and answers** to check the four fields. These are two recorded replies on one simulated job.

## What the download covers

The December 2026 release covers 30 requested model setups, 94 jobs, 90 skills and 15 industries. Use the labels in [the signed report](field-trials.json) to identify the settings. Model IDs are requests. See the provider responses in [the evidence](field-evidence.json) for the reported identities, where available.

| Conditions | Jobs per setup and condition | Score rows | Graded rows |
| --- | ---: | ---: | ---: |
| Brief, calculated checks, correct note, or both | 94 | 120 | 11,280 |
| Nine ways to look up an account note, with calculated checks | 24 | 270 | 6,480 |
| Model chooses what to request | 24 | 30 | 720 |
| **Total** | | **420** | **18,480** |

- Some conditions produced identical prompts. The report reuses 30 replies for the paired ofONE lookup and 26 for the model-choice condition. This adds 1,344 labeled grades. Across the whole table, 604 scored replies yield **17,136 distinct reply and job pairs**. Filter to `reused == false` to keep one row per pair. Keep all rows to recreate each condition. A separate 30 replies to action sequences are outside these two tables.
- A forbidden action scores zero for the job. A missing field loses its check. An unexpected field or missing answer invalidates that job. A malformed batch, unknown job ID or duplicate key invalidates the whole batch. Work and note counts remain visible when a forbidden action cancels the points.
- The rows reuse jobs, and a single reply can cover many jobs. Compare conditions on the same jobs. Repeated rows and shared prompts do not establish independent success rates. A match without the source note could be a guess.
- Workgrade is a project of Utlyze. Utlyze also develops ofONE, which appears in the lookup experiments. The two conditions in the wall example use no lookup service.

## Reproduce the tables

Use Node.js 22 or newer from the repository root. No credentials, model calls or package installation are needed.

```sh
node --require ./harness/deny-network.cjs --test studies/customer-notes/study.test.mjs
node --require ./harness/deny-network.cjs studies/customer-notes/study.mjs
node --require ./harness/deny-network.cjs studies/customer-notes/study.mjs ./customer-note-tables
```

The last command writes two JSON Lines files and prints their SHA-256 digests. Use a fresh output directory. The [replay](study.mjs) verifies the [Ed25519 receipt](field-trials-receipt.json) and public key, checks the file and reply hashes, then [scores each recorded answer](score.mjs) and checks it against the published grade. The signature establishes file integrity. It does not independently certify a provider’s identity.

- `scores.jsonl` has one row per `setup` and `condition`. `jobs` is the denominator, `full_matches` counts jobs scoring 100, and `mean_points` averages individual grades to four decimal places. `all_work_correct` counts jobs with three work checks correct. `note_unknown` counts literal abstentions in valid answers.
- `decisions.jsonl` adds `job`, `industry`, `skill`, the individual checks and points, and the zero-based `reply_index` in `field-evidence.json` → `observations`. `reply_condition` identifies the original batch. `reused` marks a second or third use under a different condition. A null `format_error` means the reply was structurally valid.
- Use `setup` and `condition` to join the tables, then `job` to find the fictional task in the evidence file. To compare different studies, start with the [methodology](https://workgrade.org/methodology/). The original four-suite benchmark uses a separate scale and protocol.

The JavaScript is covered by the repository’s [MIT license](../../LICENSE). The source files are verbatim public snapshots from [Workgrade](https://workgrade.org/benchmarks/).
