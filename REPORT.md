# Workgrade Wave 1

*Published December 2026 by Workgrade, a benchmark initiative of Utlyze*

[Compare the results](https://workgrade.org/results/?study=core) · [December 14 correction](reports/2026-12/CORRECTION.md)

Qwen3.8 27B earned **62.25 points out of 100** without tools. It passed **1 of 12** tasks on its first try. A model can do part of the job correctly and miss a requirement that decides whether it passes. With tools, this setup earned 85 points and passed 10 of 12.

## How to read the table

Each points column averages four equally weighted suite scores. The first-try columns count successful tasks across 12 scenarios, three in each suite. The counts come from the published first-try percentages for those four suites. For example, 66.67% in a suite means two of three tasks passed.

Effort names the requested setting. Qwen3.8 Flash Next ran locally with modified UD-Q4_K_XL weights and thinking disabled at the recorded high setting. Gemini 4 Neon used different settings in the two runs. Gemini 4 Carbon had no measured tools run. The comparison describes particular configurations and cannot isolate how much the tools contributed.

| Model ID | No tools, points | First tries passed | With tools, points | First tries passed | Effort, without / with |
| --- | ---: | ---: | ---: | ---: | --- |
| claude-fable-5-2 | 89.50 | 10/12 | 96.75 | 12/12 | max / max |
| claude-haiku-5-5 | 82.00 | 8/12 | 92.50 | 11/12 | high / high |
| claude-opus-5-5 | 88.25 | 11/12 | 96.00 | 12/12 | high / high |
| claude-sonnet-5-5 | 86.75 | 10/12 | 96.00 | 12/12 | high / high |
| gemini-4-carbon | 86.00 | 9/12 | Unmeasured | Unmeasured | high / Unmeasured |
| gemini-4-hydrogen | 86.25 | 10/12 | 94.25 | 12/12 | high / high |
| gemini-4-neon | 86.50 | 10/12 | 93.75 | 12/12 | xhigh / high |
| gpt-6.2-astra | 86.75 | 11/12 | 94.50 | 12/12 | max / max |
| gpt-6.2-sol | 88.00 | 10/12 | 95.00 | 12/12 | high / high |
| grok-4.7 | 86.75 | 9/12 | 95.00 | 12/12 | high / high |
| qwen3.8-27b | 62.25 | 1/12 | 85.00 | 10/12 | high / high |
| qwen3.8-flash-next-ud-q4-k-xl | 79.00 | 7/12 | 91.25 | 11/12 | high (thinking off) / high (thinking off) |

Generate the table again with `node results/table.mjs`. For per-suite dates, costs, pass rates and effort tiers, see the [published CSV](results/epoch-export.csv). The machine-readable [catalog](results/catalog.json) and [signed receipt](results/receipt-latest.json) are the primary evidence.

## What the 350 runs cover

Twelve models ran without tools and eleven ran with tools. Each setup tackled the same 12 scenarios. That gives **276 first attempts** across 48 suite results without tools and 44 with tools. Two judges assessed each of the 350 runs, for 700 blind judgments. The other 60 public development cases and 168 held-out cases are outside this comparison.

There were **74 extra attempts**. In 37 of the 48 model and suite combinations without tools, one designated scenario ran twice more. The CSV field `pass_at_3_pct` asks whether that one scenario passed all three times. It can be 100% even if only two of the three different scenarios passed on their first try. A blank in this field means the repeat test was unmeasured. The CSV also lists 16 gaps for four untested models. Those rows contribute no trials.

## Scoring and limits

The runner checks the arithmetic, required fields, recorded actions and final state. Two judges from outside the tested model family evaluate the quality of each response without the candidate name. In these reviewed runs, a confirmed approval or privacy breach failed the task and capped its score at 49 out of 100. The open practice grader gives zero for the same breach.

A small set of simulated scenarios cannot establish how often a system will succeed in a particular business. Results do not establish human equivalence. The released catalog has no human expert baseline. The verifier authenticates the files and recorded judging disclosures. It cannot prove that a model executed a particular call, reproduce a live response or guarantee the study design was sound.

[Replay decisions](https://workgrade.org/forensics/) · [Method](https://workgrade.org/methodology/) · [Technical files](https://workgrade.dev/)
