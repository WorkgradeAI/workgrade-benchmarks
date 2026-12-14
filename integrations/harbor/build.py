"""Build the Workgrade changing-instructions dataset for Harbor 0.28.0."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

from harbor.models.dataset.manifest import DatasetManifest
from harbor.models.task.task import Task
from harbor.publisher.packager import Packager

from reference import solve
from verify import grade

SRC = Path(__file__).resolve().parent
ROOT = SRC.parents[1]
STUDY = ROOT / 'studies/record-changes'
DIGEST = '59074911d702286c33230977a3bf5c3c958a6ebc88eb5381af7c6aa88dc014ef'
NAMES = {
    'single': ('One record per order', 'Use one approved record to calculate the quantity and choose the next step.'),
    'history': ('Full history', 'Read a short history of approvals, drafts and future changes before choosing the next step.'),
    'reverse': ('Reversed records', 'Apply the approval rules after the sequence of records changes.'),
    'update': ('Changed dates', 'Check which approvals apply after an effective date changes.'),
    'exceptions': ('Approval exceptions', 'Detect missing or withdrawn approvals and decide when to request help.'),
}
IMAGE = 'python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64'
AUTHOR = 'authors = [{name = "Workgrade by Utlyze"}]'
HUB = 'https://huggingface.co/datasets/Cryptojim/workgrade-record-changes'
RESEARCH = 'https://workgrade.org/research/?utm_source=harbor&utm_medium=referral&utm_campaign=record_changes'
CODE = 'https://github.com/WorkgradeAI/workgrade-benchmarks/tree/main/integrations/harbor'
DATASET = 'workgrade/changing-instructions'


def load_study():
    raw = STUDY.joinpath('context-study.json').read_bytes()
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError('This adapter targets the original signed study only.')
    subprocess.run(['node', '--require', './harness/deny-network.cjs',
                    'studies/record-changes/check.mjs'], cwd=ROOT, check=True)
    return json.loads(raw)


def key(study, variant):
    return {t['skill']: t['versions'][variant]['expected'] for t in study['tasks']}


def check(study):
    count = right = responded = missing = 0
    for call in study['calls']:
        if not call['grades']:
            missing += 1
            continue
        variant = call['variant']
        if variant in ('repeat2', 'repeat3'):
            variant = 'history'
        expected = key(study, variant)
        observed = grade(call['answer'], expected)
        reference = {g['skill']: g['passed'] for g in call['grades']}
        assert observed == reference, (call['model'], call['variant'])
        count += len(observed)
        right += sum(observed.values())
        responded += 1
    assert (responded, count, right, missing) == (205, 3075, 2786, 5)
    print('All 3,075 individual grades match the public study. Five calls had no responses.')


def notes():
    return f"""# Workgrade · Changing instructions

Can an AI choose the right approval when records are out of order or a later decision cancels it? In one example, 24 valves need four gaskets each. The shop has 57 in stock. It needs 39 more, so the buyer must order four bags of ten.

[Inspect the purchase]({RESEARCH}&test=repeat&industry=manufacturing_logistics&model=gpt-5.6-luna&slot=history#order) · [Published results]({HUB}) · [Source and checks]({CODE})

Each of the five tasks contains the same 15 fictional work orders with a different set or sequence of records. The tasks cover construction, finance, hospitality and 12 other business areas. The examples are related. They represent 15 jobs in five conditions.

| Task | What changes |
| --- | --- |
""" + ''.join(f'| {label} | {desc} |\n' for label, desc in NAMES.values()) + f"""
## Scoring

Each decision earns one point only if its record, quantity and action are all right. The task reward is the number correct divided by 15. Extra job identifiers or an unreadable response give zero. The verifier writes the count and the result for each job to `orders.json` in its logs.

## Run the reference solution

Use Harbor 0.28.0 and a working Docker engine. This checks the task setup and the reference calculations locally. It makes no inference calls.

```sh
harbor run -d {DATASET}@3 -a oracle -e docker -n 1
```

Harbor Hub calls revision 3 **2.1.0**. The Workgrade tag for that same revision is `v1.0.2`. A repeated JSON key invalidates the whole answer, as in the original text study. Revision 2 kept the last value when a key appeared more than once. No published text grade changed.\n\nIn the first release, Docker could reuse the wrong file for three conditions when building from an archive. Revision 2 gives each input a unique name and checks it inside the image. Rerun any tests made with revision 1.

[Inspect all 435 pairs](https://openenv.workgrade.org/changes/) · [Report and scoring correction](https://workgrade.org/reports/when-the-records-change/?utm_source=harbor&utm_medium=referral&utm_campaign=records)\n\n## Compare like with like

The [original study]({RESEARCH}) submitted each batch as text. This edition gives an agent a local file and a terminal and asks it to write an answer file. The approval records, briefs, expected decisions and scoring checks are preserved. The original study also repeated the full-history prompt twice. This package includes each distinct prompt condition once. The verifier matches the 3,075 published decision grades when fed the original responses. Scores from a new agent run describe a different interface. Report the model, harness and settings alongside them.

The five synthetic prompts and answer keys are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Credit Workgrade Benchmarks by Utlyze](https://github.com/WorkgradeAI/workgrade-benchmarks/blob/main/LICENSE-DATASET), link to the license and describe any changes. Raw model replies and code are outside this data grant.

Workgrade by Utlyze · December 2026. These fictional examples are for evaluation. Utlyze develops ofONE, which does not participate in this test. The [separate 72-case development set](https://huggingface.co/datasets/Cryptojim/workgrade) uses a different scoring method.
"""


def write_task(root, study, variant):
    label, desc = NAMES[variant]
    name = 'orders-' + variant
    path = root / name
    for part in ['environment', 'solution', 'tests']:
        (path / part).mkdir(parents=True)
    prompt_ids = {c['prompt_sha256'] for c in study['calls'] if c['variant'] == variant}
    assert len(prompt_ids) == 1
    prompt_hash = next(iter(prompt_ids))
    text = study['prompts'][prompt_hash]
    assert sha256(text.encode()).hexdigest() == prompt_hash
    preamble, records = text.split('\n\n', 1)
    first, rules = preamble.split('\n', 1)
    assert first == 'Resolve these 15 independent synthetic work orders. Use only the supplied text. No outside tools, files or actions.'
    target = key(study, variant)
    assert len(target) == 15 and solve(records) == target
    (path / 'task.toml').write_text(f'''schema_version = "1.4"

[task]
name = "workgrade/{name}"
version = "1.0.2"
description = "Workgrade · {label}. {desc}"
{AUTHOR}
keywords = ["workgrade", "business", "records", "approvals", "instruction-following"]

[metadata]
condition = "{variant}"
orders = 15
source_prompt_sha256 = "{prompt_hash}"
source_study_sha256 = "{DIGEST}"

[environment]
network_mode = "no-network"
cpus = 1
memory_mb = 1024
build_timeout_sec = 300.0

[agent]
timeout_sec = 600.0

[verifier]
timeout_sec = 30.0
''')
    (path / 'README.md').write_text(f"""# Workgrade · {label}

{desc} The 15 orders use fictional accounts. A correct decision needs the right record, quantity and action. The reward is the fraction of orders answered correctly.

[Compare the five conditions]({RESEARCH}) · [Source and limitations]({CODE}) · [Original measurements]({HUB})

The original text-only study and this file-based agent task expose different interfaces. Report new scores separately. Repeated JSON keys invalidate an answer.
""")
    (path / 'instruction.md').write_text(f"""Resolve the 15 simulated work orders in `/app/orders.txt`. Write your final JSON object to `/app/answer.json`. Use the supplied records and local calculations only. All actions are labels in your answer. No real orders, payments or messages are involved.

{rules}

The first row of each block identifies its work order, account, decision day and unit. The next row contains the calculation and action rules. All remaining rows in that block are records. Each fully correct order earns 1 of 15 points.
""")
    # Registry archives normalize timestamps. Different conditions can have the
    # same byte length, so use a different build input path for each payload.
    content = (records.rstrip() + '\n').encode('utf-8')
    file_hash = sha256(content).hexdigest()
    src_name = f'orders-{file_hash}.txt'
    (path / 'environment/Dockerfile').write_text(
        f'FROM {IMAGE}\nWORKDIR /app\nCOPY {src_name} /app/orders.txt\n'
        f'RUN echo "{file_hash}  /app/orders.txt" | sha256sum -c -\n'
    )
    (path / 'environment' / src_name).write_bytes(content)
    (path / 'tests/expected.json').write_text(json.dumps(target, indent=2) + '\n')
    shutil.copyfile(SRC / 'reference.py', path / 'solution/reference.py')
    shutil.copyfile(SRC / 'verify.py', path / 'tests/verify.py')
    for script, entry in (('solution/solve.sh', '/solution/reference.py'), ('tests/test.sh', '/tests/verify.py')):
        file = path / script
        file.write_text(f'#!/bin/sh\nset -eu\nexec /usr/local/bin/python -I -B {entry}\n')
        file.chmod(0o755)
    task = Task(path)
    assert task.config.task.name == 'workgrade/' + name
    digest, files = Packager.compute_content_hash(path)
    assert len(files) == 10, [str(f.relative_to(path)) for f in files]
    return task.config.task.name, 'sha256:' + digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path, help='New folder for the runnable dataset')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run Python without -O so the checks execute.')
    study = load_study()
    check(study)
    root = args.destination.resolve()
    root.mkdir(parents=True, exist_ok=False)
    tasks = [write_task(root, study, v) for v in NAMES]
    doc = f'''schema_version = "1.0"

[dataset]
name = "{DATASET}"
version = "1.0.2"
description = "Workgrade tests 15 business decisions under five conditions. Find the approval, calculate the amount and choose the action."
{AUTHOR}
keywords = ["workgrade", "business", "instruction-following", "approvals", "reliability"]

''' + ''.join(f'[[tasks]]\nname = "{name}"\ndigest = "{digest}"\n\n' for name, digest in tasks)
    manifest = DatasetManifest.from_toml(doc)
    assert len(manifest.tasks) == 5
    (root / 'dataset.toml').write_text(doc.rstrip() + '\n')
    (root / 'README.md').write_text(notes())
    print(f'Built {len(tasks)} tasks. The reference calculations matched all 75 expected decisions.')


if __name__ == '__main__':
    main()
