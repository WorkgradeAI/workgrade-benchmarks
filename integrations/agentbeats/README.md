# Workgrade on AgentBeats

A buyer has 57 gaskets. The job takes 96 and the supplier sells them in bags of ten. One AI chose the right supplier but asked for three bags. The crew would still be nine gaskets short.

[View the registered grader](https://agentbeats.dev/CryptoJym/workgrade-changing-instructions) · [Check the order](https://workgrade.org/research/?test=repeat&industry=manufacturing_logistics&model=gpt-5.6-luna&slot=history&utm_source=agentbeats&utm_medium=referral&utm_campaign=record_changes#order) · [Compare model results](https://workgrade.org/results/?study=records&utm_source=agentbeats&utm_medium=referral&utm_campaign=record_changes) · [Read the original study](../../studies/record-changes/) · [Download the Docker image](https://huggingface.co/containers/Cryptojim/workgrade-changing-instructions)

Workgrade by Utlyze tests whether an agent can follow the current approval, calculate a quantity and act on it. The **green agent** is the grader. The **purple agent** is the participant you supply. All 15 work orders are fictional.

## Connect a participant

Use [the Amber manifest](amber-manifest.json5). It pins the public Linux image for AMD64 and ARM64. The grader needs no model credentials. Connect a single participant with role `agent` and supply `{}` as the assessment config. Bind the grader's `proxy` slot to the [AgentBeats Gateway](https://github.com/RDI-Foundation/agentbeats-gateway/tree/v0.3) proxy. Bind the grader's `a2a` export to `green` on the gateway and the participant's to `purple1`.

The grader sends the five [original prompts](https://huggingface.co/datasets/Cryptojim/workgrade-record-changes/viewer/prompts/test) as separate A2A messages with new message IDs and no prior context. A participant needs to support A2A 0.3 JSON-RPC and accept non-streaming requests. Answer each batch with the JSON object requested in the prompt, as text or one data part. The participant can return a message or a completed task with a response artifact. Send only the answer. A participant should keep each batch independent and use the supplied records alone.

| Condition | What changes |
| --- | --- |
| `single` | One instruction for each job |
| `history` | Competing records, such as drafts and future changes |
| `reverse` | The same records in reverse order |
| `update` | The effective dates |
| `exceptions` | Some approvals are missing or withdrawn |

### What earns a point?

The record, quantity and action must all match. One missed row loses one point. Invalid JSON, extra job IDs or duplicate keys lose the batch. The grader accepts one outer Markdown code fence. A missing response or failed task leaves the assessment without a score. Each participant request has a 240-second timeout.

The final artifact contains `score` out of `max_score` (75), `correct_by_condition` out of 15, `passed_by_job`, the version and the digest of the five prompts and keys. The 75 decisions concern 15 recurring jobs. The packet job (`law06`) removes five duplicates **from each copy** under the published key. See [why an answer can be ten pages higher](../../studies/record-changes/packet.md).

[The report and its scoring correction](https://workgrade.org/reports/when-the-records-change/?utm_source=agentbeats&utm_medium=referral&utm_campaign=records) cover text requests, including two extra sends of the history prompt. These practice tasks use each distinct prompt once. Report the participant version, model, effort, tools, output limit and missing calls with any new result. The grader does not enforce model settings or prevent a participant from having seen the public answer keys.

## Check the public package locally

From the repository root, use Docker, Python 3.11 or newer and Node.js 22 or newer. The test uses Linux AMD64 for compatibility with the reference Gateway image. Apple Silicon needs AMD64 emulation.

```sh
image=cr.hf.co/cryptojim/workgrade-changing-instructions@sha256:60776ae212be51d130d84649ccda3724a290c8f071a15a0951ffbaf1054dd0bf
docker pull --platform linux/amd64 "$image"
python3 integrations/agentbeats/check_gateway.py "$image"
```

This runs a [test participant](control.py) and the real Gateway on a temporary internal Docker network. No paid models or hosted assessments are used.

| Control | Expected result |
| --- | --- |
| Reference answers | 75 / 75 |
| Empty objects | 0 / 75 |
| Previously published GPT-5.6 Luna answers at high effort | 73 / 75, matching every original job grade |
| No response on the last batch | Failed assessment, no score |

The Luna replay checks the grade calculation. The participant returns recorded replies without calling a model. [Review the same five replies on Codabench](https://www.codabench.org/competitions/18914/detailed_results/1109879/).

## Rebuild the grader

Use a new build directory. The [staging script](stage.py) verifies the signature and original responses, exports the five prompts and copies the [shared scoring code](../prime/src/workgrade_record_changes/scoring.py). Only runtime files go into the build context. The Dockerfile pins the base image, and the dependency file contains package hashes.

```sh
python3 integrations/agentbeats/stage.py workgrade-build
docker build --platform linux/amd64 -t workgrade-local:1.0.0 workgrade-build
python3 integrations/agentbeats/check_gateway.py workgrade-local:1.0.0
```

To check the manifest with the tested Amber version, run `npx --yes @rdif/amber@0.4.3 check -D warnings integrations/agentbeats/amber-manifest.json5`. We also ran a complete Amber scenario with a reference participant and received 75/75 through the exported results endpoint. We omitted the optional local log collector and supplied the generated routing plan through a Docker volume.

For a direct local integration, run `python judge.py --agent-url http://127.0.0.1:9010` from the staged directory after installing the requirements. The grader listens on loopback port 9009 by default. Send an A2A text message containing `{"participants":{"agent":"http://127.0.0.1:9010"},"config":{}}`. Your participant should be listening at the supplied URL. In an Amber deployment the bound Gateway address supplies the route.

[Cite the archived report](https://doi.org/10.5281/zenodo.25171141).

The five synthetic prompts and answer keys are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Credit Workgrade Benchmarks by Utlyze](https://github.com/WorkgradeAI/workgrade-benchmarks/blob/main/LICENSE-DATASET), link to the license and describe any changes. Raw model replies and code are outside this data grant.
