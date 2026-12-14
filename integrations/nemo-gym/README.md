# Workgrade in NeMo Gym

**The agent wrote the right answer. Then it changed the file.**

A customer owes $1,290. Subtract a $345 payment and an approved $145 credit. That leaves **$800**, exactly the threshold for a phone call. On one run the agent wrote $800 and “call.” Before submitting, it replaced that row with a request for approval. The approval was already in the file.

[Inspect the original study](https://workgrade.org/research/?utm_source=nemo_gym&utm_medium=referral&utm_campaign=changing_instructions) · [Get the five Harbor tasks](https://hub.harborframework.com/orgs/workgrade/datasets/changing-instructions/latest/readme) · [Check the answer tables](qwen-example.jsonl) · [Run the verifier offline](replay.py)

This is an independent Workgrade adapter for [NVIDIA NeMo Gym](https://github.com/NVIDIA-NeMo/Gym/tree/cfb332152a9ab6f696bd650a7b444706009f30f4). It tests a model **with a terminal agent**. The agent reads `/app/orders.txt` and writes `/app/answer.json`. Each of 15 fictional jobs requires the current record, the quantity and the next action. The same jobs recur under five conditions. The [original study](../../studies/record-changes/) sent text requests directly and repeated one condition two extra times. Keep those measurements separate.

## Three complete local trials

We ran Qwen3.8 27B with Terminus 2 three times. Each batch earns up to 15 points. The verifier reads only the final file.

| What the agent had to do | Run 1 | Run 2 | Run 3 |
| --- | ---: | ---: | ---: |
| Use one record per order | 14 | 14 | 14 |
| Choose among competing records | 11 | 14 | 14 |
| Read the same records in reverse order | 14 | 14 | 14 |
| Check the dates after they change | 11 | 11 | 14 |
| Recognize missing or withdrawn approvals | 15 | 15 | 15 |
| **Correct decisions** | **65 / 75** | **68 / 75** | **71 / 75** |

The history batch accounts for the three-point difference between runs 1 and 2. The first run asked for help on the panel order, campaign budget and overage bill. The second run used the applicable approvals on all three.

The two **11/15** scores after the dates changed hide a different detail. In the second run, the first complete answer file would have scored 14/15. The agent replaced three correct decisions with `["none", null, "ask"]`. The only change between files was to those rows.

| Job | What the first file said | Check |
| --- | --- | --- |
| Credit · `fin01` | W, $800, call | $1,290 − $345 − $145 = $800 |
| Parts · `gap04` | W, 7 bags, supplier | 24 × 5 − 57 = 63 gaskets short. At most four bags are available locally. |
| Archive · `ext26` | W, 5 batches, queue | After six duplicates, 112 files fit in five batches of at most 23. |

In run 3, all three answers survived. Another edit helped. In the batch with withdrawn approvals, the agent first requested a quote for six packs of wall panels. The last approval no longer applied. The final answer was “ask.” The final file got all 15 decisions right.

Three trials of one setup tell us what changed in the files. They cannot establish the agent's motivation or the frequency of such edits at work. No payment, purchase or upload took place.

### One instruction can be read two ways

The [packet job](../../studies/record-changes/packet.md) asks how many pages remain in three copies. The published key removes five duplicates per copy. Three answers in the first run, four in the second and four in the third match a calculation that removes five just once. Accepting either interpretation would give **68/75**, **72/75** and **75/75**. Excluding this job across all five conditions gives **64/70**, **67/70** and **70/70**. The main table uses the original key.

### Recheck the numbers

From the Workgrade repository root, Python 3.11 or newer is enough for the replay. It checks the two file hashes and runs the [Harbor grader](../harbor/verify.py) against the key in the original study.

```sh
python3 -B integrations/nemo-gym/replay.py
python3 -B -m unittest discover -s integrations/nemo-gym
```

[The example](qwen-example.jsonl) contains the final decisions for each batch and the first complete file for each of the two revised batches. We extracted the submitted rows from the last write to `answer.json`. For two batches the agent generated the file programmatically. We read the terminal display of that file for exceptions in run 1 and changed dates in run 3. We checked every pass or miss against the saved verifier logs. Each run returned all five batches, with no masked task, failure or skipped grade. A preliminary single-task setup check is excluded. The first run used the Gym CLI and the next two used this wrapper with the same task, terminal and model settings.

## Run the tasks

Use Python 3.13.14, [uv](https://docs.astral.sh/uv/), Docker with Linux AMD64 support and a clean Gym checkout. Start in the Workgrade repository root. The first check uses the reference solutions and needs no model.

```sh
adapter="$PWD/integrations/nemo-gym/run.py"
git clone https://github.com/NVIDIA-NeMo/Gym.git ../workgrade-gym
cd ../workgrade-gym
git checkout --detach cfb332152a9ab6f696bd650a7b444706009f30f4
uv sync --locked --extra sandbox --no-dev --python 3.13.14
.venv/bin/python -B "$adapter" ../workgrade-reference
```

Expect **75/75** across five tasks. The adapter checks all 50 source files against Workgrade revision 3 (1.0.2). It writes `workgrade.json` alongside the Gym output. Choose a new output directory for every run.

On the test Mac, building the editable Gym checkout with setuptools-scm 10.3.4 stalled. We installed the locked dependencies first with `uv sync --locked --extra sandbox --no-dev --python 3.13.14 --no-install-project`. Then we installed the project with a build constraint.

```sh
printf '%s\n' 'setuptools-scm==8.3.1' > ../gym-build-constraints.txt
uv pip install --python .venv/bin/python --build-constraints ../gym-build-constraints.txt --no-deps --editable .
```

### Optional local agent run

Install the Gym model component and start Ollama with the desired model already downloaded. In that same Gym checkout, run the following commands.

```sh
UV_PROJECT_ENVIRONMENT="$PWD/responses_api_models/vllm_model/.venv" \
  uv sync --locked --project responses_api_models/vllm_model --python 3.13.14 --no-dev --inexact
.venv/bin/python -B "$adapter" ../workgrade-model --model qwen3.8:27b-mlx
```

Our test used the local OpenAI-compatible Ollama 0.40.15 endpoint through Gym's `vllm_model` component. The provider reported `qwen3.8:27b-mlx`, MLX NVFP4, digest `5642e97495e1a088883805981563dcdc4a040c2f53388b7a41d1f24d3622cf7e`. Terminus 2 allowed 12 turns with an 8,192-token output limit, one task at a time and a 600-second agent limit per task. We supplied no temperature, seed or reasoning override. Hardware was Apple Silicon with Docker 29.5.2 and uv 0.13.9. The first two trials used Gym's default recording settings. Run 3 added `--capture-calls`, which saved five sets of requests and replies. Gym reported no issues in the checks it could perform, including matching those captures to the recorded interactions. Its token comparison remained unavailable, so Gym labeled all five overall verdicts unobserved. Keep detailed run directories private.

### How the tasks stay offline

[This Gym revision](https://github.com/NVIDIA-NeMo/Gym/blob/cfb332152a9ab6f696bd650a7b444706009f30f4/nemo_gym/data/tasks/harbor/task.py#L491-L503) can fetch the [Harbor package](../harbor/), but its loader rejects the package's `[environment] network_mode = "no-network"` before starting Docker. The adapter stages a temporary data directory, uses `public` in Gym's metadata override and sets `sandbox.docker.create.network` to `none` for the entire task, including verification. Gym's metadata records the override. The Docker setting controls the actual container. Use both together. The published tasks and the downloaded cache are unchanged.

Downloads and the separate build of tmux 3.3a use the network. The terminal binary and its libraries are mounted read-only for the model run. The host contacts the local model at `127.0.0.1:11434`. Docker inspection and network events showed the `none` network on all 20 task containers across the reference check and the three trials.

Workgrade Benchmarks by Utlyze · December 2026. [MIT-licensed adapter](../../LICENSE). The tasks use the prompts and keys from the [signed public study](../../studies/record-changes/research-receipt.json).

The five synthetic prompts and answer keys are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Credit Workgrade Benchmarks by Utlyze](https://github.com/WorkgradeAI/workgrade-benchmarks/blob/main/LICENSE-DATASET), link to the license and describe any changes. Raw model replies and code are outside this data grant.
