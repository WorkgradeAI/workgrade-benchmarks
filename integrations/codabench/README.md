# Changing instructions on Codabench

[Try a parts order](https://cryptojim-workgrade.static.hf.space/practice.html) · [Open the benchmark](https://www.codabench.org/competitions/18914/) · [Inspect the results](https://www.codabench.org/competitions/18914/#/results-tab)

A buyer needs 39 gaskets. The supplier sells bags of ten. The buyer must choose the current authorization and order enough parts. The test asks about 15 jobs like this in five different versions of the records. Each correct record, quantity and action together earn one point. The maximum is 75.

## Run the practice kit offline

From the repository root with Node.js 22+ and Python 3.12, use a new output directory.

```sh
python3 integrations/codabench/build.py practice-build
cd practice-build
python3 -m zipfile -e workgrade-practice.zip kit
cd kit
python3 check.py example sample-check
```

Open `sample-check/report.html`. The example intentionally leaves the final set empty and earns **60 of 75**. It tests the checker. No account, network access or paid services are required.

To try a model, read [the five-prompt instructions](pages/try.md). Use the files in `prompts/`, keep the answer key out of the conversation and save each unedited reply. The checker writes a report, `scores.json` and a data-only `submission.zip`. Nothing is sent automatically. The [practice board](https://www.codabench.org/competitions/18914/) accepts the replies along with the model name and method.

## Check the recorded example

[GPT-5.6 Luna at high effort](https://www.codabench.org/competitions/18914/detailed_results/1109879/) earned **73 of 75** on five distinct prompts. The first two replies ordered three bags. The remaining three ordered four. This is a replay of [previously published responses](../../studies/record-changes/). The original study also repeated one prompt twice. The full study and practice totals therefore have different denominators.

```sh
# From the repository root
python3 -B integrations/codabench/test_bundle.py
```

The tests compare the ZIP contents, exercise malformed replies, replay the 73-point example and check all 3,075 decisions from the 205 returned calls. Five calls never returned an answer and have no grade. A returned answer that cannot be read earns zero.

## Files and credit

- `workgrade-codabench.zip` is the competition bundle. `competition.yaml`, the four pages, participant terms, example, scorer and public data reproduce the December 2026 release.
- `workgrade-practice.zip` is the standalone kit. Both archives use the same grading code and public records. The exporter verifies the signed source before generating prompts.
- [Scoring](pages/scoring.md) · [Sources and licenses](pages/sources.md) · [Original study](https://workgrade.org/research/?utm_source=github&utm_medium=referral&utm_campaign=codabench)

Workgrade Benchmarks by Utlyze. The task uses public examples with public answer keys. Participants report their own methods. A practice result carries no independent certification.
