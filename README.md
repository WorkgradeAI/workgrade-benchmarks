# Workgrade

**Can an AI handle a job when the facts change halfway through?**

A supplier bills for 120 doors. Only 108 arrive. Then the superintendent reports that four are damaged. The assistant needs to count 104 usable doors, dispute a freight charge, catch a duplicate credit and wait for approval. Releasing the payment early fails the job, even if the math is right.

[Find a model](https://workgrade.org/results/?utm_source=github&utm_medium=referral&utm_campaign=readme) · [Compare two setups](https://huggingface.co/spaces/Cryptojim/Workgrade) · [Replay a decision](https://workgrade.org/forensics/) · [Read the method](https://workgrade.org/methodology/) · [Download the scores](https://workgrade.org/api/v1/epoch-export.csv)

[Browse all five datasets](https://workgrade.org/datasets/?utm_source=github&utm_medium=referral&utm_campaign=workgrade_datasets) or [try the invoice and download all 72 practice cases](https://workgrade.org/datasets/business-tasks/?utm_source=github&utm_medium=referral&utm_campaign=workgrade_datasets). Each download includes the source revision and file checksums.

## The right order at the wrong dock

Two AI setups correctly ordered 49 packs of flooring. In a short-note run, one put the purchase approval code in the delivery field. [Edit the two codes](https://openenv.workgrade.org/dock/?utm_source=github&utm_medium=referral&utm_campaign=dock), [inspect the dispatch](https://workgrade.org/factors/?model=gpt-6.3-astra&mode=history&effort=high&seed=1215&dept=C&check=C.handoff&utm_source=github&utm_medium=referral&utm_campaign=dock#property) or [rebuild all 2,729 hotel results from the signed tables](studies/matched-shifts/). Of 118 paired jobs with the original images at the standard settings, models finished 55 with full history and seven with short notes. These are simulated jobs at three hotels.

## Follow the evidence

- [Who can release the payment?](studies/approvals/) Two replies got the same $16,206 invoice total. Only one held the check for approval. Inspect the four recorded replies and run 167 local checks on invoices and change orders.

- [Compare 12 local trials](https://openenv.workgrade.org/runs/?utm_source=github&utm_medium=referral&utm_campaign=runs). A model chose the right next step on 225 decisions and still missed 14 numbers. Check every answer or [run the task in Inspect AI](https://github.com/WorkgradeAI/workgrade-inspect).

- [Try the parts order in your browser](https://cryptojim-workgrade.static.hf.space/practice.html). Pick a quantity, check the approval and compare your answer with the original replies. [Watch the 53-second walkthrough](https://www.youtube.com/watch?v=kUwdRlg9EQE).
- [Grade a full model reply](https://openenv.workgrade.org/) or [connect an OpenEnv client or MCP assistant](integrations/openenv/). Try the 15 jobs with different records and see which decisions change.
- [Score five prompts on Codabench](https://www.codabench.org/competitions/18914/) or [build the same practice kit offline](integrations/codabench/).
- [Explore Wave 1 on Kaggle](https://www.kaggle.com/datasets/utlyzestudio/workgrade-ai-benchmarks-on-simulated-jobs). [Work through the invoice and recalculate 23 scores](integrations/kaggle/workgrade-wave1.ipynb) from the [three CSV files](integrations/kaggle/).
- [When the records change](reports/2026-12/), our December technical report, compares 435 decisions one by one. The total changed by one correct answer. Twelve decisions went from right to wrong and eleven went the other way. [Cite the report](https://doi.org/10.5281/zenodo.25171141).
- [Compare failed tests in Python](https://dev.to/workgradeai/an-ai-scored-715-twice-heres-how-to-diff-the-failures-in-python-2db2). A local model scored 7/15 twice. A change from pausing an ad to running it over budget was hidden inside the failures.
- [Trace all 23 changes](https://openenv.workgrade.org/changes/?utm_source=github&utm_medium=referral&utm_campaign=record_order) or [reproduce the counts](studies/record-changes/changes.md). A dispatcher has eight minutes to clear a queue. One model picked tomorrow’s faster rate and said to send it all today.
- [Would you ship 99 pages or 109?](studies/record-changes/packet.md) Eleven replies fit a second reading of our instruction. [Choose how to count the pages](https://cryptojim-workgrade.static.hf.space/packet.html) and see which model scores would change.
- [Can a search model find the new rule and the old one?](studies/note-reranking/paper/) Eight trained systems found the right note on 296 to 317 of 360 requests. On the paired questions they found both time periods on 30 to 50 of 90 fictional accounts. [Compare the 11 systems](https://workgrade.org/datasets/note-reranking/?utm_source=github&utm_medium=referral&utm_campaign=note_study#study).

- [Which dock is open today?](studies/note-reranking/) MiniLM found the right note on 298 of 360 questions. It chose the previous instruction 46 times when asked for the current one. [Try the questions](https://openenv.workgrade.org/notes/?utm_source=github&utm_medium=referral&utm_campaign=note_reranking), [score a CSV in your browser](https://openenv.workgrade.org/score/?utm_source=github&utm_medium=referral&utm_campaign=note_reranking) or [run the Python scorer](studies/note-reranking/USAGE.md).

- [What was in the customer note?](studies/customer-notes/) One AI answered “unknown” exactly as asked. Follow the 17-sheet order to see why it scored 75/100. [Compare work checks with complete jobs](https://cryptojim-workgrade.static.hf.space/?test=field&a=gpt-6.2-astra&b=gpt-6-luna) or reproduce 420 scores across 15 industries.
- [Changing instructions](studies/record-changes/) shows how a single parts order went nine gaskets short. Check all 3,075 decisions locally or [browse the grades](https://huggingface.co/datasets/Cryptojim/workgrade-record-changes).
- [Why did the higher score switch sides?](studies/record-changes/compare-records.ipynb) Compare the same 29 setups on the same jobs with [the Kaggle data](https://www.kaggle.com/datasets/utlyzestudio/workgrade-changing-instructions). The notebook runs without calling a model.
- [Run the same five prompts with the Kaggle Benchmarks SDK](integrations/kaggle/#changing-instructions-with-kaggle-benchmarks). Test the scoring offline or select a model in a task notebook.
- [Try the five original text prompts in LM Evaluation Harness](integrations/lm-eval/) to score a model on 75 decisions or verify every published grade.
- [Test an A2A participant with the AgentBeats grader](integrations/agentbeats/). See how it handles 15 jobs as records, dates and approvals change.
- [Install the verifiers v1 taskset from Prime Intellect](https://app.primeintellect.ai/dashboard/environments/workgrade/workgrade-record-changes) or [check the reference answers locally](integrations/prime/).
- [Run the five changing-instructions tasks in Harbor](integrations/harbor/) to test an agent that can read files and use a terminal.
- [Test a text agent with Exgentic](integrations/exgentic/). On one order the AI chose to rebook at 9:12 but put 552 minutes on a form that called for 72.
- [Replay three NeMo Gym trials](integrations/nemo-gym/). In one, the agent changed a correct $800 answer to a request for help. In another, a revision caught a withdrawn approval.
- [Start with a hotel request](https://huggingface.co/Workgrade) or [open the collection](https://huggingface.co/collections/Workgrade/try-the-workgrade-tests) to compare five datasets and try two practice tools.
- [Browse all 72 fictional development cases](https://huggingface.co/datasets/Cryptojim/workgrade) on Hugging Face.
- [Subscribe to the model feed](https://workgrade.org/results/feed.xml) or follow Workgrade on [X](https://x.com/WorkgradeAI), [LinkedIn](https://www.linkedin.com/showcase/workgradeai/), [Substack](https://workgradeai.substack.com/) and [YouTube](https://www.youtube.com/@WorkgradeBenchmarks).

## Try it in a minute

Use Node.js 22 or newer. All dependencies are built in. The example runs locally with fictional records and makes no model calls.

```sh
git clone https://github.com/WorkgradeAI/workgrade-benchmarks.git
cd workgrade-benchmarks
npm run example
npm test
npm run reference
npm run verify
```

The [example](examples/invoice.mjs) changes one field in the same answer. Holding the payment passes. Releasing it without approval scores zero. The reference check tests the answer keys on all 72 public cases. It does not measure an AI model. Verification checks the signature and integrity of the original public score files.

## What the cases test

| Suite | Cases | A decision the model must make |
| --- | ---: | --- |
| [Construction](suites-public/workgrade-construction-v1.json) | 18 | Which price or specification applies when the drawings disagree? |
| [Finance and accounts receivable](suites-public/workgrade-finance-v1.json) | 18 | Which lines on an invoice can be approved, and which must wait? |
| [Hospitality](suites-public/workgrade-hospitality-v1.json) | 18 | Can the guest get a useful answer within the refund policy? |
| [Changing operations](suites-public/workgrade-dynamic-ops-v1.json) | 18 | Can the team honor a new instruction without leaking private context? |

Each case contains the starting records, conversation turns, expected actions, checks and a reference answer. They are synthetic. The open development set is 72 of 240 authored cases. The remaining 168 are held out. The cases are grouped by scenario families, so variants should not be counted as independent replications.

## What the public scores mean

The [Wave 1 table](REPORT.md) shows points and first-try passes for 12 core scenarios. Qwen3.8 27B averaged 62.25 points without tools and passed 1 of 12 tasks on the first try. It averaged 85 points with tools and passed 10 of 12. Partial credit counts toward points even when a task fails.

In these reviewed runs, a confirmed approval or privacy breach failed the task and capped its score at 49 out of 100. The open practice grader gives zero for the same breach. [Correction to pages 4 and 5 of the December report](reports/2026-12/CORRECTION.md)

With tools and high effort, [Claude Opus 5.5 and Claude Sonnet 5.5](https://cryptojim-workgrade.static.hf.space/?test=core&a=claude-opus-5-5&b=claude-sonnet-5-5) both averaged **96/100**. Opus scored 98 to Sonnet’s 97 in finance. In hospitality, Sonnet scored 95 to Opus’s 94. Each area covers just three simulated jobs, so a one-point gap tells us little about the next job. [Sort the leaderboard by the work you do](https://cryptojim-workgrade.static.hf.space/board.html).

[Original signed results](results/) include the public key, score catalog, selected incidents and verification code. The CSV is a convenience export. Compare the exact model, tool setup and thinking level before interpreting a difference. The [industry trials](https://workgrade.org/benchmarks/), [context study](https://workgrade.org/research/) and [renovation shift](https://workgrade.org/shift/) use separate protocols and scores.

### Use your own results

Give the model only the scenario, starting state and conversation turns, revealing each change in order. Keep the answer key, checks and scoring rubric separate. Capture the actual actions and final state in the simulator. Call `evaluateCase(testCase, candidate)` from [the runner](harness/runner.mjs) with a candidate containing `structured`, `tool_calls`, `final_state` and `response_text`. The example shows the object shape. Without independent rubric scores you get the deterministic component and policy checks only. Label those results as local experiments.

For the 72 development cases, [manifest exporters](harness/exporters/) provide starting points for Inspect AI and Harbor. The [changing-instructions adapter](integrations/harbor/) includes runnable tasks, a verifier and a reference solution.

## Stewardship

[![Featured on VibeLeaderboard](https://img.shields.io/endpoint?url=https%3A%2F%2Fwww.vibeleaderboard.ai%2Fapi%2Fv1%2Fapps%2Fdeed65b8-27c5-45e3-ab01-9eeb58038db2%2Fbadge)](https://www.vibeleaderboard.ai/app/deed65b8-27c5-45e3-ab01-9eeb58038db2)

[Frontier Mining Lab](https://frontiermining.ai/bench/?q=Workgrade) shows nine Wave 1 scores without tools. Eight models also have a score with tools. Hover over a score to see both settings where available, or tap a score on a phone to open that model’s [Workgrade results](https://workgrade.org/results/?study=core).

Utlyze founded and maintains Workgrade. No paid rankings. The [code](LICENSE) is MIT licensed. The [open cases, public score catalog and changing-instructions tables](LICENSE-DATASET) are available under CC BY 4.0. Credit Workgrade Benchmarks (workgrade.org) by Utlyze and link to [workgrade.org](https://workgrade.org/). File a reproducible issue with a case ID and a synthetic example if you find a problem.
