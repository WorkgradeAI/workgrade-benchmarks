---
title: Workgrade · Changing instructions
emoji: 🧾
colorFrom: green
colorTo: gray
sdk: docker
app_port: 8000
pinned: false
short_description: Test 15 work orders across five versions of the records.
tags:
  - openenv
  - agent-evaluation
  - agent-environment
  - workgrade
  - instruction-following
  - reinforcement-learning
datasets:
  - Cryptojim/workgrade-record-changes
---

# Workgrade · Changing instructions

Which approval is still in force? A buyer needs 39 gaskets. Buy three bags of ten and the crew will come up nine short. This exercise checks whether a model can find the right record, calculate the amount and choose the next action.

[Compare published results](https://workgrade.org/results/?study=records&utm_source=openenv&utm_medium=referral&utm_campaign=records) · [Inspect the order](https://workgrade.org/research/?test=repeat&industry=manufacturing_logistics&model=gpt-5.6-luna&slot=history&utm_source=openenv&utm_medium=referral&utm_campaign=records#order) · [Study and verification](https://github.com/WorkgradeAI/workgrade-benchmarks/tree/main/studies/record-changes)

The five prompts ask about the same 15 simulated jobs. Every prompt gets a fresh episode and a single answer. One correct decision is worth 1/15 of the reward. Missing, malformed or incorrect decisions earn zero. An invalid overall response earns zero. A call that never returns should be recorded separately as missing.

| Seed | Records |
| --- | --- |
| 0 | One applicable record |
| 1 | Full history, the default |
| 2 | The same history in reverse order |
| 3 | Changed effective dates |
| 4 | Special approvals and withdrawals |

The browser offers five unchanged example replies from the GPT-5.6 Luna setup at high effort. It scored 14, 14, 15, 15 and 15 out of 15. This is a replay. The original study also ran the full history two more times. [Read the five-page report and correction](https://workgrade.org/reports/when-the-records-change/?utm_source=openenv&utm_medium=referral&utm_campaign=records) · [Cite version 1.0](https://doi.org/10.5281/zenodo.25171141).

## Try it online

[Grade a reply in your browser](https://openenv.workgrade.org/) or run `python -m pip install openenv==1.0.0` and connect to Workgrade’s public endpoint. You can read the exercise and submit an empty answer without paying for model calls.

```python
from openenv.core import GenericEnvClient

with GenericEnvClient(base_url="https://openenv.workgrade.org").sync() as client:
    start = client.reset(seed=1)
    print(start.observation["prompt"])
    result = client.step({"answer": "{}"})
    print(result.observation["correct"], result.reward)  # 0, 0.0
```

The hosted endpoint uses `/ws` for OpenEnv sessions. See the [HTTP reference](https://openenv.workgrade.org/openapi.json) for the independent grader, prompts and schema. The [Hugging Face edition](https://huggingface.co/spaces/Cryptojim/workgrade_orders) uses the same browser scorer. Its WebSocket example connects to Workgrade. The Docker image is for running your own server.

## See how the replies changed

[Compare 12 practice trials](https://openenv.workgrade.org/runs/?utm_source=github&utm_medium=referral&utm_campaign=runs) in Inspect AI, Exgentic and NeMo Gym. Select a score, then select a job to see the record, calculation and next step for all three attempts. In a separate signed study, [23 decisions changed grade](https://openenv.workgrade.org/changes/?utm_source=github&utm_medium=referral&utm_campaign=record_order) when the same records appeared in reverse order.

## Ask an assistant

Find [`org.workgrade/benchmarks` in the Official MCP Registry](https://registry.modelcontextprotocol.io/v0.1/servers?search=workgrade). Add `https://openenv.workgrade.org/mcp` to an MCP client as a Streamable HTTP server without authentication. Try asking “How did GPT-5.6 Luna score on changing instructions? Link to the original results.” The public tools are read-only.

| Tool | Result |
| --- | --- |
| `workgrade_results` | Lists the models in the [current table](https://workgrade.org/results/) or reads the scores for one model. For example, use `{"model":"gpt-5.6-luna","study":"records"}`. Follow `next_offset` for longer lists. |
| `workgrade_prompt` | Returns the selected exercise and its SHA-256. Choose `single`, `history`, `reverse`, `update` or `exceptions`. |
| `workgrade_grade` | Takes the `condition` and `prompt_sha256` from that exercise plus an unedited `answer` string. It reports each decision and the total. This does not publish a score. |

Use a full model name from the score table or an exact ID. Some studies use shorter labels for the same setup. Each model’s `studyCounts` covers all pages for the selected studies. If a setup has no scores for a requested study, the lookup says so. It keeps similarly named setups separate.

**How can a model get most answers right and finish zero jobs?** Ask for `{"model":"gpt-5.6-luna","study":"field"}`. With tools and the customer note withheld, this setup got 274 of 282 work checks right. It followed the instruction to answer “unknown” for the saved detail on all 94 jobs. A complete job requires all three work answers, the saved detail and no rule violation, so the count was 0/94. When given the note with the tools it got 279 of 282 work checks right and completed 92/94 jobs.

[See the guest’s room request](https://workgrade.org/benchmarks/?industry=hospitality&task=hos04&metric=recall&a=gpt-5.6-luna%2Ctools&b=gpt-5.6-luna%2Ccombined&utm_source=github&utm_medium=referral&utm_campaign=results#trial). Both replies got the three work answers right. One said “unknown” for the guest’s preference and earned 75/100 on that job. The other answered “garden” and earned 100/100. The individual example gives partial credit. The lookup counts only complete jobs.

A `field` row keeps its original `label` and identifies how the customer detail was handled in `customerNote`. The `guestExample` link opens the selected setup first and a comparison for the same model, effort and set of jobs. For the 94-job runs it pairs the same work tools with and without the note. The example illustrates one job. It cannot tell us how another run will go.

**What if the model has to ask for the note?** In the 24-job subset, [compare choosing tools with automatic delivery](https://workgrade.org/benchmarks/?industry=hospitality&task=hos04&metric=recall&a=claude-haiku-5-5%2Crequested&b=claude-haiku-5-5%2Clookup-ofone_provider_pair&utm_source=github&utm_medium=referral&utm_campaign=mcp#trial). Both setups draw on the same recorded ofONE lookup. In the first, the model chose which checks and records to request, then received only what it asked for. In the second, the checks and search result arrived automatically. The prompts and number of turns also differed. This comparison alone cannot tell us what caused a score difference. Utlyze develops ofONE.

For the other 24-job results, each search method is compared with taking the newest note. The newest-note result opens alongside SQLite FTS5.

For changing instructions, each `example` opens the parts order, one of 15 jobs. [Compare GPT-5.6 Luna’s three replies](https://workgrade.org/research/?test=repeat&industry=manufacturing_logistics&model=gpt-5.6-luna&slot=repeat2&utm_source=github&utm_medium=referral&utm_campaign=mcp#order). A, B and C identify replies to the same prompt. The order varied. The `at` field marks the start of the last attempt for a score, including any retry.

**Which job cost the point?** A model can pass the parts order and miss another job. For a score below 15, the server checks the [published grades](https://workgrade.org/api/v1/context-study.json). For readable replies, follow the `evidence` links in `misses` to see each job that lost credit. For example, [Grok 4.5 missed the packet job](https://workgrade.org/research/?test=change&industry=legal_compliance&model=grok-4.5&slot=update&utm_source=github&utm_medium=referral&utm_campaign=mcp#order). The instruction has two possible readings. The [scoring note](../../studies/record-changes/packet.md) explains the published answer and how the totals change if either reading counts. If the grades are unavailable or don’t match the attempt, the score remains visible without the extra links.

**What does zero mean?** When every job in a reply failed because the grader could not read the JSON, the lookup adds `"reply":"unreadable"`. A zero alone does not establish the cause. The `recordCoverage` field lists missing conditions separately. For example, `qwen3.8:27b-mlx` returned two unreadable replies. The other five conditions have no score.

In the 12 business tasks, `firstAttempts` counts how many jobs passed on the first try. The separate score out of 100 gives partial credit.

MCP grading sends the practice reply to the hosted server. Keep private material out of the exercise. For the original test format, give the prompt to a separate model without tool access, then bring its reply back for grading.

### Check the connection

[Copy the server address](https://openenv.workgrade.org/#mcp-tools) and open the tool list in your client. You should see three Workgrade tools. Ask for the changing-instructions scores for `gpt-5.6-luna`, then compare the result with the [published measurements](https://workgrade.org/results/). A lookup reads the existing scores without running the model.

On December 13, 2026, we tested the remote connection with a local Docker MCP Gateway catalog. It returned the seven published changing-instructions rows for that model and graded the five sample replies at 14, 14, 15, 15 and 15 out of 15. An empty answer earned zero. See the [public replies and scoring method](../../studies/record-changes/).

For a private concern, use the [Workgrade reporting contact](../../SECURITY.md).

## Run the environment

From the public [Workgrade repository](https://github.com/WorkgradeAI/workgrade-benchmarks), use Node.js 22+ and Python 3.12. These commands export the signed inputs into a fresh folder, install the client and verify the original grades.

```sh
python integrations/openenv/build.py build/workgrade_orders
python -m pip install ./build/workgrade_orders
python integrations/openenv/tests/check.py build/workgrade_orders
python -m workgrade_orders.server.app
```

From a second terminal, connect a client. Replace the empty object with the model's original reply. Keep the complete prompt intact and run each condition in a fresh model conversation without tools.

```python
from workgrade_orders import WorkgradeOrdersAction, WorkgradeOrdersEnv

with WorkgradeOrdersEnv(base_url="http://localhost:8000").sync() as client:
    start = client.reset(seed=1)
    print(start.observation.prompt)
    result = client.step(WorkgradeOrdersAction(answer="{}"))
    print(result.observation.correct, result.reward)
```

The app grades pasted replies in the browser. It serves each WebSocket independently. For HTTP clients, `GET /orders` lists the prompts. `POST /grade` takes `condition`, `prompt_sha256` and `answer`. A WebSocket client or direct API request sends the reply to the chosen server. Use only the synthetic exercise. Never send customer data, passwords or API keys. To run an agent privately, choose your local server.

The public prompts and keys are useful for practice and reproducibility. Sharing the same cases across prompts limits what the scores say about performance elsewhere. These are developer exercises. Keep scores on unseen tests separate.

## Find this environment in a local catalog

In a Git checkout of the public Workgrade repository, OpenEnv 1.0 can build a catalog of the committed metadata without starting the exercise.

```sh
openenv catalog build --repository . --repository-uri https://github.com/WorkgradeAI/workgrade-benchmarks.git --root integrations --publisher workgrade.org --namespace workgrade --output catalog.json
openenv discover "work orders" --catalog catalog.json --json
```

## Reproduce the hosted tools

In the source repository, build the Python package above first. Install `mcp==2.3.0` for the protocol check. Use Node.js 22+ with npm and the same Python environment.

```sh
python integrations/openenv/edge/build.py build/workgrade_orders build/hosted https://openenv.workgrade.org
node integrations/openenv/tests/check-browser.mjs build/hosted
node integrations/openenv/tests/check-results.mjs
python integrations/openenv/tests/hosted.py https://openenv.workgrade.org
python integrations/openenv/tests/check-mcp.py https://openenv.workgrade.org
```

The build creates a static browser exercise and a Pages project. To include the two comparison pages, downloads and sitemap in that project, [attach the study readers](../../studies/record-changes/readers/#rebuild-and-check). Only the latter contains the MCP server. Its pinned dependencies and license notices are separate from the Python environment. The Python server uses OpenEnv’s native simulation API and its own default MCP route.

Workgrade Benchmarks by Utlyze · December 2026 · [Source](https://github.com/WorkgradeAI/workgrade-benchmarks/tree/main/integrations/openenv) · [Data](https://huggingface.co/datasets/Cryptojim/workgrade-record-changes). The code is MIT licensed. Utlyze maintains Workgrade and builds ofONE, which was not used in this study.

The five synthetic prompts and answer keys are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Credit Workgrade Benchmarks by Utlyze](https://github.com/WorkgradeAI/workgrade-benchmarks/blob/main/LICENSE-DATASET), link to the license and describe any changes. Raw model replies and code are outside this data grant.
