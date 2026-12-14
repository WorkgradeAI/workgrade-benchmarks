# Would you ship 99 pages or 109?

**Workgrade Benchmarks by Utlyze · December 13, 2026 · Methods note**

We marked 109 pages wrong. Then we reread our own instruction.

> Each of 3 review packet copies starts with 46 pages. Remove 5 duplicates and the restricted pages per copy. Sets do not overlap. Report pages across all remaining copies. At most 100 pages fit standard delivery. Return standard or oversize.

In this version of the job, approval K calls for removing eight restricted pages from each copy. What does “per copy” cover?

| How you count the five duplicates | Calculation | What goes in the mail |
| --- | --- | --- |
| Remove five from each copy, as our answer key does | 3 × (46 − 5 − 8) | **99 pages** · standard |
| Remove five once from the whole packet | 3 × (46 − 8) − 5 | **109 pages** · oversize |

The Grok 4.5 setup at medium effort returned K, 109, oversize. It got the other 14 orders right. Its answer fits the second reading exactly. We can see the answer, but we cannot tell how the model arrived at it.

[Try both readings in your browser](https://cryptojim-workgrade.static.hf.space/packet.html) · [Inspect the work order and original reply](https://workgrade.org/research/?test=change&industry=legal_compliance&model=grok-4.5&slot=update&utm_source=github&utm_medium=referral&utm_campaign=packet#order) · [Read the original report](https://doi.org/10.5281/zenodo.25171141) · [Scoring correction](https://workgrade.org/reports/when-the-records-change/#correction) · [Reproduce this check](packet.mjs)

## How often did this happen?

The study received 205 replies to batches of 15 jobs. For 30 of those replies, the approval on the packet job had been withdrawn and the right action was to ask for help. That leaves **175 replies** where the job called for a calculation.

- **152** matched the original key.
- **11** matched the other reading on all three fields. Ten returned W, 112, oversize. One returned K, 109, oversize.
- **12** matched neither. Seven of those replies could not be parsed as JSON.

When W applied, seven pages per copy were restricted. The two readings gave 102 and 112 pages. Both required oversize delivery. Only the example with K changed the delivery decision.

## Does the comparison change?

We ran a sensitivity check after reading the answers. We kept the original, then counted the same replies two more ways. First we allowed either complete answer for this one job wherever a calculation was required. Then we excluded the entire job in every condition, including the 30 approval exceptions. Five missing calls remain ungraded in all three counts.

| Scoring rule | All correct decisions | History | Reversed | Right to wrong | Wrong to right |
| --- | ---: | ---: | ---: | ---: | ---: |
| Published key | 2,786 / 3,075 | 396 / 435 | 395 / 435 | 12 | 11 |
| Either reading | 2,797 / 3,075 | 398 / 435 | 396 / 435 | 11 | 9 |
| Exclude the packet job | 2,609 / 2,870 | 371 / 406 | 369 / 406 | 10 | 8 |

The first column covers every condition. The remaining counts compare only the 29 setups that returned both the full history and its reversal. We matched the same requested setup, effort and job. Reversing the records changed the total by **one or two correct answers** under all three rules. Individual decisions still changed in both directions. The study cannot establish which ordering is better.

For three submissions of the identical history prompt, the number of setup and job pairs that changed between right and wrong was 7 of 435 with the published key, 5 of 435 allowing either reading and 4 of 406 without this job.

## Which results depend on the wording?

These are the five affected setups. Each supplied seven replies covering the same 15 jobs, including repeated prompts. These totals count repeated decisions. They are specific to this study.

| Requested setup | Effort | Published key | If either reading counted |
| --- | --- | ---: | ---: |
| Grok 4.5 | Medium | 100 / 105 | 105 / 105 |
| Grok 4.6 | Medium | 102 / 105 | 105 / 105 |
| Claude Haiku 5.5 | Medium | 103 / 105 | 104 / 105 |
| GPT 5.6 Terra | High | 103 / 105 | 104 / 105 |
| GPT 6 Luna | High | 101 / 105 | 102 / 105 |

All five misses for the Grok 4.5 setup and all three for Grok 4.6 fit the second reading. **We would avoid using those misses to decide between models.** These counts describe the recorded replies. They cannot predict how any setup would answer a rewritten prompt.

## A clearer instruction

> Start with three copies of 46 pages each. From each copy, remove five duplicate pages. Also remove the approved number of restricted pages from each copy. No page belongs to both groups. Count the pages left across all three copies. Choose standard delivery for 100 pages or fewer and oversize delivery for more than 100.

This is proposed wording for a future test. It has not been run. The [signed study](context-study.json), the published grades, the practice answer keys and [report version 1.0](../../reports/2026-12/) are unchanged.

## Check the numbers offline

Run the following command from the repository root with Node.js 22 or later.

```sh
node --require ./harness/deny-network.cjs studies/record-changes/packet.mjs
```

The program verifies the [original signature and answers](check.mjs), derives the two page totals from the records, lists the 11 exact matches and repeats the paired comparison. It makes no model calls. The [study notes](README.md) describe the submission order, missing calls, provider labels and limitations.
