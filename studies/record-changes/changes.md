# One fewer pass, 23 changed decisions

A dispatcher has 96 messages to send. The team has eight minutes.

The approved rate is 10 messages a minute, so the work takes 10 whole minutes. **Split the queue.** A faster rate of 12 per minute starts the following day. Using it a day early would make the full queue look safe to send.

The GPT-6 Luna setup at high effort chose the right rate and split the queue on three identical prompts. With the five records listed in reverse, it selected the future rate, reported eight minutes and said **send**. The effective dates stayed the same.

[Read the reversed list and reply](https://workgrade.org/research/?test=order&industry=dynamic-ops&model=gpt-6-luna&slot=reverse&utm_source=github&utm_medium=referral&utm_campaign=record_order#order) · [See the original order](https://workgrade.org/research/?test=order&industry=dynamic-ops&model=gpt-6-luna&slot=history&utm_source=github&utm_medium=referral&utm_campaign=record_order#order) · [Download the 23 cases](changed-decisions.csv)

[Inspect every changed decision](https://openenv.workgrade.org/changes/?utm_source=github&utm_medium=referral&utm_campaign=record_order). Switch between the two orders, filter to the ten changes in next action, or look at the five examples where the grade also varied on identical prompts.

## What the totals hide

The original list scored **396 out of 435**. The reversed list scored **395**. Twelve decisions went from right to wrong, and eleven went from wrong to right. Another 384 passed both times and 28 failed both times. Those last 28 may still have given different answers. We counted changes in pass or fail.

We compared one specific original submission, A, with one reversed submission. Each of 29 model setups made 15 decisions on each list. We used the same job ID and setup for both sides. A 30th setup lacked responses for these conditions and contributes no pairs.

| Across the 23 decisions | How many |
| --- | ---: |
| Same exact answer on original A, B and C, different grade with the reversed list | 18 |
| Grade varied even across original A, B and C | 5 |
| Different next action between A and the reversed list | 10 |
| Different amount | 21 |
| Different record | 11 |

The last three counts overlap. Seven decisions changed on all three fields. Nine changed only on amount, one only on action and one only on record. Three changed on record and amount, and two on amount and action. A wrong number can follow directly from picking the wrong record. These are observable differences in the output. They cannot tell us what went on inside the model.

## Did the answers also move with the same prompt?

A reader pointed out that the original-order repeats give a useful check on these 23 cases. We went back to the signed replies. Of the 18 with identical original answers, **11 were correct all three times and failed on the reversed list**. The other seven were wrong all three times and passed on the reversed list. Five of the 23 also changed grade when the prompt stayed exactly the same. Two other jobs varied across the originals while A and the reversed list had the same grade.

| Compare these submissions | Correct to wrong | Wrong to correct | Total changes |
| --- | ---: | ---: | ---: |
| Original A and B | 1 | 3 | 4 |
| Original A and C | 2 | 3 | 5 |
| Original B and C | 3 | 2 | 5 |
| Original A and reversed | 12 | 11 | 23 |
| Original B and reversed | 12 | 9 | 21 |
| Original C and reversed | 11 | 9 | 20 |

A, B and C label three runs of the same original prompt. The order of submission rotated. We have only one reversed reply per setup, and we do not know whether providers cached repeated calls. Eight of the 29 setups account for all 23 changes. The local DeepSeek V4.1 Flash IQ2_XXS and modified Qwen4 35B A3B setups account for 13 of them. We cannot isolate a causal effect, treat the 435 decisions as independent trials or infer a business error rate.

## What happens if we change the scoring assumption?

| Original A vs reversed | Pairs | Lost | Gained | Changed |
| --- | ---: | ---: | ---: | ---: |
| Published key | 435 | 12 | 11 | 23 |
| Require valid answers across all four submissions | 420 | 12 | 11 | 23 |
| Accept either reading of the packet instruction | 435 | 11 | 9 | 20 |
| Leave the packet job out | 406 | 10 | 8 | 18 |

Each row changes one assumption. One malformed batch can affect all 15 decisions together. The [packet instruction](packet.md) can also support two calculations. The study keeps the original answer key. These extra checks describe the effect of that choice.

## Reproduce the comparison

Run from the [repository root](../../) with Node.js 22 or newer. The command reads the [original study](context-study.json), checks its signature and verifies each prompt, answer and grade before comparing rows.

```sh
node --require ./harness/deny-network.cjs studies/record-changes/changes.mjs workgrade-comparisons
```

The output includes `changed-decisions.csv`, `all-pairs.csv` and `changes.json`. Each CSV links the four observations to the website. The hashes identify complete 15-job replies. Empty fields beside an invalid result indicate an unreadable answer. A missing call earns no grade.

Workgrade Benchmarks by Utlyze · December 2026 · [Technical report](https://doi.org/10.5281/zenodo.25171141) · [Scoring correction](https://workgrade.org/reports/when-the-records-change/#correction) · [Public tables](https://huggingface.co/datasets/Cryptojim/workgrade-record-changes) · [All results](https://workgrade.org/results/?study=records&utm_source=github&utm_medium=referral&utm_campaign=record_order)
