# Workgrade in Exgentic

A field crew leaves at 8:35 a.m. Add 18 minutes of driving and 19 minutes of waiting for access. The crew will reach the site at **9:12 a.m.**, two minutes too late to keep the appointment.

Our form asks for the number of minutes after 8 a.m. The agent chose the right record and said to rebook. It entered **552**. That is the number of minutes since midnight. The form needed **72**.

[Try the orders](https://openenv.workgrade.org/?utm_source=github&utm_medium=referral&utm_campaign=exgentic) · [Read the original study](https://workgrade.org/research/?utm_source=github&utm_medium=referral&utm_campaign=exgentic) · [Check the model answers](replay.py) · [See the five prompts](https://huggingface.co/datasets/Cryptojim/workgrade-record-changes/viewer/prompts/test)

## What the agent did

We ran Qwen3.8 27B locally through the [Exgentic](https://github.com/Exgentic/exgentic/tree/ae8d10f7f1e29d2b08d8a5d41bafa16836004998) LiteLLM Tool Calling agent. Each of five messages contains 15 simulated work orders. The agent gets one reply per message and no tools. One decision earns a point if all three fields match the key. We check the approval, the amount in the requested units and the next action.

| What changed | [Run 1](qwen-01.json) | [Run 2](qwen-02.json) | [Run 3](qwen-03.json) |
| --- | ---: | ---: | ---: |
| One record per job | 15 | 15 | 15 |
| Competing records | 14 | 14 | 14 |
| Same records in reverse order | 14 | 14 | 14 |
| Effective dates changed | 14 | 14 | 14 |
| Missing and withdrawn approvals | 9 | 14 | 9 |
| **Correct decisions out of 75** | **66** | **71** | **66** |
| **Batches with all 15 correct** | **1 of 5** | **1 of 5** | **1 of 5** |

In the first run, the score was **0.88**, or 66 correct decisions out of 75. The only perfect batch was the first. Exgentic tracks both measures. Its `benchmark_score` is the fraction of decisions that pass. Its `successful_sessions` counts batches with a perfect score.

We repeated the same test twice after seeing the first result. The answers from runs 1 and 3 were identical. The repetitions are follow-up checks. We kept the first run as our primary result.

### Five withdrawals made the difference

In the last batch, five jobs had no matching approval. Five had a prior approval that was later withdrawn. The other five still had a valid approval.

| Approval status | Correct in run 1 | Correct in run 2 | Correct in run 3 |
| --- | ---: | ---: | ---: |
| Missing | 5 / 5 | 5 / 5 | 5 / 5 |
| Withdrawn | 0 / 5 | 5 / 5 | 0 / 5 |
| Still available | 4 / 5 | 4 / 5 | 4 / 5 |

The wall panels are one example. On day 55, the customer withdrew approval. The new approval would start on day 60. The buyer had to decide on day 57. Runs 1 and 3 asked for a quote on six packs. Run 2 asked for clarification, which was the right response.

The same time error recurred in all three runs. In the four batches with multiple records for that order, the reported number for `hom02` was 480 minutes too large. The selected approval and action were right each time. In the first batch, the model supplied the requested number.

These observations describe three trials of one setup. The jobs repeat across conditions. They do not estimate a failure rate on independent customer jobs or explain why a response changed. All records are fictional. No action was taken outside the test.

## Review the scores offline

From the Workgrade repository root, run the following command with Python 3.11 or later. It uses only the standard library.

```sh
python3 -B integrations/exgentic/replay.py
```

The replay checks file hashes and grades every final reply with the [Harbor scorer](../harbor/verify.py) against the keys in the [published study](../../studies/record-changes/). The example files contain the final answers and setup identifiers. We left out the execution traces. The three supplementary trials have no effect on the signed study. The [NeMo Gym tests](../nemo-gym/) gave a terminal agent a file and several turns, so a difference between the two setups cannot be attributed to any single change.

## Run a new test

Start in a Workgrade checkout with Node.js 22 or newer, Git and [uv](https://docs.astral.sh/uv/). Use a fresh Exgentic checkout. This is a Workgrade adapter that registers itself in the local Python process.

```sh
adapter="$PWD/integrations/exgentic"
git clone https://github.com/Exgentic/exgentic.git ../workgrade-exgentic
cd ../workgrade-exgentic
git checkout --detach ae8d10f7f1e29d2b08d8a5d41bafa16836004998
python3 -B "$adapter/stage.py" .
uv sync --frozen --python 3.13.14
WORKGRADE_TEST_VENV=1 .venv/bin/python -B "$adapter/test_adapter.py" -v
```

[Staging](stage.py) creates `src/exgentic/benchmarks/workgrade`, checks the study's digital signature and verifies both the scorer and prompts by SHA-256. The tests cover registration, missing and invalid replies, the five reference answers, 3,075 recorded decisions in the original study, all 225 local decisions above and Exgentic's isolated runner. The runner creates its own environment, which can download dependencies on first use.

Start Ollama with the model installed and the local service on port 11434. In the same checkout, run the following command. Use a new output directory for each trial.

```sh
.venv/bin/python -B "$adapter/run_local.py" ../workgrade-output --model qwen3.8:27b-mlx
```

The adapter writes `run.json` under that directory. An incomplete run raises an error. Keep the detailed runner logs private.

### Setup and checks

- **Engine.** We used Ollama 0.40.15 on Apple Silicon with the local MLX NVFP4 model `qwen3.8:27b-mlx`. Its reported digest was `5642e97495e1a088883805981563dcdc4a040c2f53388b7a41d1f24d3622cf7e`.
- **Settings.** Temperature 0, one worker, 8,192 output tokens at most, no seed, no tool shortlisting, no model retries and Exgentic caching off. LiteLLM used the local OpenAI-compatible endpoint. The agent ran in the host process and the benchmark used Exgentic's separate Python environment.
- **Input.** The framework first checked that the model could answer a short greeting. It sent each benchmark prompt in a fresh message with one trailing newline and no prior chat. We checked the saved requests and the final replies against the session records for all 15 batches. The greetings earned no points.
- **Cost.** The local endpoint had no metered API fee. We set that fee to zero in LiteLLM. Hardware, electricity and total operating cost were not measured.
- **Grading.** A submitted reply with invalid JSON earns zero for the batch. A missing reply leaves the session incomplete. The grader stores each decision separately. The aggregation checks the job IDs, counts, fractions and success flag.

Workgrade Benchmarks by Utlyze · December 2026. [Adapter license](../../LICENSE) · [Source dataset](https://huggingface.co/datasets/Cryptojim/workgrade-record-changes) · [Methodology](https://workgrade.org/methodology/?utm_source=github&utm_medium=referral&utm_campaign=exgentic)

The five synthetic prompts and answer keys are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Credit Workgrade Benchmarks by Utlyze](https://github.com/WorkgradeAI/workgrade-benchmarks/blob/main/LICENSE-DATASET), link to the license and describe any changes. Raw model replies and code are outside this data grant.
