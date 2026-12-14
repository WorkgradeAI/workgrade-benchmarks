# When the records change

**Workgrade Benchmarks by Utlyze · Technical report 1.0 · December 13, 2026**

**Correction · December 14, 2026.** On page 4, the example of paying a supplier early describes the open practice grader. Page 5 incorrectly extends the automatic zero to the reviewed Wave 1 runs. In those runs, a confirmed approval or privacy breach failed the task and capped the score at 49 out of 100. All numbers in the table stand. [Read the correction for pages 4 and 5](CORRECTION.md) · [Download the one-page note](Workgrade-correction-2026-12-14.pdf)

[Abstract and citations](https://workgrade.org/reports/when-the-records-change/) · [Read the five-page report](Workgrade-technical-report-2026-12.pdf) · [Download the PDF](https://raw.githubusercontent.com/WorkgradeAI/workgrade-benchmarks/report-2026-12-v1.0/reports/2026-12/Workgrade-technical-report-2026-12.pdf) · [Compare models](https://workgrade.org/results/?utm_source=github&utm_medium=referral&utm_campaign=report_2026_12)

When we reversed the records for each work order, the total fell from **396 to 395 correct decisions**. But the change affected 23 decisions. Twelve went from right to wrong. Eleven went from wrong to right.

**Methods note** · [Would you ship 99 pages or 109?](../../studies/record-changes/packet.md) We checked how two readings of one instruction affect the comparison. The PDF and its signed source data are unchanged.

## One service invoice

A $1,290 invoice has a $345 payment and a $220 credit. The remaining $725 calls for an email. At $800 or more the clerk should call instead.

The local DeepSeek V4.1 Flash setup chose credit B in both answers. In the original order it got $725 and chose email. After we reversed the records it reported $820 and chose a phone call. [Inspect both answers](https://workgrade.org/research/?test=order&industry=finance&model=deepseek-v4.1-flash-1017-iq2-xxs&slot=reverse#order).

## All 435 comparisons

We matched the requested model, effort and job for the 29 setups that returned both answers. Each saw 15 work orders per request. The reversed version changed the order of five records, keeping their contents and the correct answers fixed. The four columns below count jobs. A correct job needs the right record, amount and action together.

| Requested setup | Effort | Both correct | Lost | Gained | Both wrong |
| --- | --- | ---: | ---: | ---: | ---: |
| `claude-fable-5-2` | high | 15 | 0 | 0 | 0 |
| `claude-haiku-5-5` | medium | 14 | 1 | 0 | 0 |
| `claude-opus-5-5` | high | 15 | 0 | 0 | 0 |
| `claude-sonnet-5-5` | high | 15 | 0 | 0 | 0 |
| `deepseek-v4.1-flash-1017-iq2-xxs` | thinking off | 4 | 3 | 3 | 5 |
| `gemini-4-carbon` | high | 15 | 0 | 0 | 0 |
| `gemini-4-hydrogen` | high | 15 | 0 | 0 | 0 |
| `gemini-4-neon` | high | 15 | 0 | 0 | 0 |
| `gemini-pro-orchestrator` | default | 15 | 0 | 0 | 0 |
| `gemini-pro-orchestrator-argon` | default | 15 | 0 | 0 | 0 |
| `gemini-pro-orchestrator-neon` | default | 15 | 0 | 0 | 0 |
| `gpt-5.6-luna` | high | 14 | 0 | 1 | 0 |
| `gpt-5.6-sol` | high | 15 | 0 | 0 | 0 |
| `gpt-5.6-terra` | high | 15 | 0 | 0 | 0 |
| `gpt-6-astra` | high | 15 | 0 | 0 | 0 |
| `gpt-6-luna` | high | 12 | 3 | 0 | 0 |
| `gpt-6-sol` | high | 15 | 0 | 0 | 0 |
| `gpt-6.1-sol` | high | 15 | 0 | 0 | 0 |
| `gpt-6.1-terra` | high | 15 | 0 | 0 | 0 |
| `gpt-6.2-astra` | high | 15 | 0 | 0 | 0 |
| `gpt-6.2-sol` | high | 15 | 0 | 0 | 0 |
| `gpt-6.3-astra` | high | 15 | 0 | 0 | 0 |
| `grok-4.5` | medium | 14 | 0 | 1 | 0 |
| `grok-4.6` | medium | 14 | 0 | 1 | 0 |
| `grok-4.7` | medium | 15 | 0 | 0 | 0 |
| `grok-4.7-build-fast` | medium | 15 | 0 | 0 | 0 |
| `llama3.1:8b` | thinking off | 0 | 0 | 0 | 15 |
| `qwen3.8-flash-next-ud-q4-k-xl` | thinking off | 9 | 0 | 3 | 3 |
| `qwen4-35b-a3b-obliterated` | thinking off | 3 | 5 | 2 | 5 |
| **All matched jobs** | | **384** | **12** | **11** | **28** |

Lost means the original answer passed and the reversed one failed. Gained means the reverse. Eight setups changed at least one outcome. Model labels identify requested configurations. Providers did not always return a separate model ID. The Qwen3.8 27B MLX setup lacked both answers and is absent here.

### How often did the same prompt work three times?

On three identical history requests, 393 of 435 setup and job pairs passed every time, seven passed some of the time and 35 never passed. The repeated calls make it hard to attribute a specific mistake to record order alone. Request order varied. Provider caching is unknown.

[The study](../../studies/record-changes/) covers 205 returned calls and 3,075 graded decisions. Five requests without an answer received no grade. Each invalid JSON response lost all 15 decisions. The [public tables](https://huggingface.co/datasets/Cryptojim/workgrade-record-changes) let you check the scores.

## Wave 1

Page four reports a separate comparison of 12 model setups without tools and 11 with tools. Each result is the mean of four suite scores over 12 simulated scenarios. Automated checks and two blind judges per response contribute to the grade. In these reviewed runs, a confirmed approval or privacy breach failed the task and capped its score at 49 out of 100. The open practice grader gives zero for the same breach. These points out of 100 use a different scale from the order decisions. The [updated model table](../../REPORT.md) pairs points with first-try passes and explains the 74 repeat attempts.

## Reproduce the report

With Node.js 22 or later, run these commands from the repository root. They verify both signed sources and use local files only.

```sh
node studies/record-changes/pairs.mjs
node results/table.mjs
```

A signature authenticates the published files. It cannot prove which backend answered. Both studies use small simulated samples. The jobs share prompts and scenarios. Results cannot estimate error rates for a particular business.

Utlyze maintains Workgrade and builds ofONE. This report excludes the separate ofONE retrieval pilot. It reports the authors’ own research and has not undergone independent peer review.

## Citation

Workgrade Benchmarks by Utlyze. *When the records change*. Technical report 1.0, December 2026. [DOI 10.5281/zenodo.25171141](https://doi.org/10.5281/zenodo.25171141) · [Tagged edition](https://github.com/WorkgradeAI/workgrade-benchmarks/tree/report-2026-12-v1.0/reports/2026-12) · [Workgrade](https://workgrade.org/)

The [Zenodo edition](https://doi.org/10.5281/zenodo.25171141) is the same PDF, available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The license applies to the report. The code and data retain their own licenses.

The Utlyze team conducted and reviewed the research and takes responsibility for the findings. OpenAI Codex assisted with test execution, analysis, verification, writing, figures and report preparation.

PDF SHA-256 · `44cf9d31bbbbbcd720307c775c902a9a927703bd07fca2700bd633767ac0a2a7`
