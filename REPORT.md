# Workgrade Wave 1

*Published December 2026 by Workgrade, a benchmark initiative of Utlyze*

The first evaluation included 350 runs and 700 blind judgments. Each of 12 model configurations tried three core scenarios in each of four suites. Eleven also ran with tools. This gives 48 scores without tools and 44 with tools. The other 60 public development cases and the private holdout are outside these headline measurements.

In a finance case a supplier billed for 120 doors. Only 108 arrived and four were damaged. The correct response also needed to account for retained funds, a duplicate credit and disputed freight. A system could calculate the right amount and still fail by releasing it without permission. [Inspect the complete case](suites-public/workgrade-finance-v1.json).

## How to read the table

Scores below are unweighted means of the four published suite scores, rounded to two decimal places. The first column describes the model without the supplied tools. The second describes the tested setup with tools. Settings can differ between runs. The comparison describes these configurations and does not isolate a causal effect of the tools.

| Model ID | Without tools /100 | With tools /100 | Thinking level, without / with |
| --- | ---: | ---: | --- |
| claude-fable-5-2 | 89.50 | 96.75 | max / max |
| claude-haiku-5-5 | 82.00 | 92.50 | high / high |
| claude-opus-5-5 | 88.25 | 96.00 | high / high |
| claude-sonnet-5-5 | 86.75 | 96.00 | high / high |
| gemini-4-carbon | 86.00 | Unmeasured | high / Unmeasured |
| gemini-4-hydrogen | 86.25 | 94.25 | high / high |
| gemini-4-neon | 86.50 | 93.75 | xhigh / high |
| gpt-6.2-astra | 86.75 | 94.50 | max / max |
| gpt-6.2-sol | 88.00 | 95.00 | high / high |
| grok-4.7 | 86.75 | 95.00 | high / high |
| qwen3.8-27b | 62.25 | 85.00 | high / high |
| qwen3.8-flash-next-ud-q4-k-xl | 79.00 | 91.25 | high / high |

Generate the table again with `node results/table.mjs`. For per-suite dates, costs, pass rates and effort tiers, see the [published CSV](results/epoch-export.csv). The machine-readable [catalog](results/catalog.json) and [signed receipt](results/receipt-latest.json) are the primary evidence.

## Scoring and limits

The runner checks the arithmetic, required fields, recorded actions and final state. Two judges from outside the tested model family evaluate the quality of each response without the candidate name. An approval or privacy violation can force a zero. These averages are points out of 100, not the percentage of jobs completed.

A small set of simulated scenarios cannot establish how often a system will succeed in a particular business. Results do not establish human equivalence. The released catalog has no human expert baseline. The verifier authenticates the files and recorded judging disclosures. It cannot prove that a model executed a particular call, reproduce a live response or guarantee the study design was sound.

[Replay decisions](https://workgrade.org/forensics/) · [Method](https://workgrade.org/methodology/) · [Technical files](https://workgrade.dev/)
