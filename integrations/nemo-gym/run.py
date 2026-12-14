"""Run Workgrade's public Harbor tasks in a temporary NeMo Gym project directory."""

import argparse
import json
import os
import shutil
import subprocess
import tempfile
import uuid
from contextlib import contextmanager
from hashlib import sha256
from math import isclose
from pathlib import Path

PIN = 'harbor:workgrade/changing-instructions@sha256:1f81c5f2c3ed5542e88c8283c4655bf493b0287569c7798366d2f66b8251ea49'
FILES_HASH = 'ee2f8fb4b242ce86781677af4f6ec9399a77b6157854e73ad74d0fc4bf11da47'
TASKS = ('orders-exceptions', 'orders-history', 'orders-reverse', 'orders-single', 'orders-update')
NAME = 'workgrade_changing_instructions'


def stage(folder, target):
    """Copy only the task bytes. Keep the package store's metadata and cached files intact."""
    target.mkdir()
    for task in TASKS:
        shutil.copytree(folder / task, target / task, symlinks=True)
    digest = sha256()
    for path in sorted(target.rglob('*')):
        if path.is_symlink():
            raise ValueError('This release has no symlinks')
        if path.is_file():
            digest.update(path.relative_to(target).as_posix().encode() + b'\0' + sha256(path.read_bytes()).digest())
    if digest.hexdigest() != FILES_HASH:
        raise ValueError('The downloaded Workgrade files differ from revision 3')


def deployment(target, volume=None, capture_dir=None):
    """Translate task-level isolation into Docker's provider setting for this run only."""
    # This Gym revision rejects no-network in a Harbor task's [environment].
    # Docker enforces isolation for the whole session, including verification.
    config = 'sandbox:\n  docker:\n    create:\n      network: "none"\n'
    if volume:
        config += f'''      extra_run_args: ["--volume={volume}:/opt/wg-terminal:ro"]
terminus_2_sandboxed_agent:
  responses_api_agents:
    terminus_2_sandboxed_agent:
      remote_tmux_binary_path: /opt/wg-terminal/tmux
      max_turns: 12
      model_output_limit: 8192
'''
    if capture_dir is not None:
        config += 'observability_enabled: true\nmodel_call_capture_servers: ["policy_model"]\n'
        config += f'model_call_capture_dir: {json.dumps(str(capture_dir.resolve()))}\n'
    profile = target.parent / 'docker.yaml'
    profile.write_text(config)
    overrides = ''.join(f'\n[gym.tasks."{name}".environment]\nnetwork_mode = "public"\n' for name in TASKS)
    (target / 'dataset.toml').write_text(f'[gym]\nsource = "{PIN}"\n' + overrides)
    return ['--sandbox', 'docker', '--config', str(profile)]


@contextmanager
def terminal(target, model):
    if not model:
        yield None
        return
    # Gym's task builder targets linux/amd64, including on Apple Silicon.
    dockerfile = target / TASKS[0] / 'environment' / 'Dockerfile'
    base = dockerfile.read_text().splitlines()[0].removeprefix('FROM ')
    volume = 'workgrade-tmux-' + uuid.uuid4().hex
    subprocess.run(['docker', 'volume', 'create', volume], check=True)
    try:
        bootstrap = Path(__file__).with_name('stage_tmux.sh').read_bytes()
        subprocess.run(['docker', 'run', '--rm', '--platform', 'linux/amd64', '-i', '-v',
                        volume + ':/opt/wg-terminal', base, 'sh', '-e'], input=bootstrap, check=True)
        subprocess.run(['docker', 'run', '--rm', '--network', 'none', '--platform', 'linux/amd64', '-v',
                        volume + ':/opt/wg-terminal:ro', base, '/opt/wg-terminal/tmux', '-V'], check=True)
        yield volume
    finally:
        subprocess.run(['docker', 'volume', 'rm', volume], check=True)


def check(output, model=None):
    """Do not turn a missed run or an infrastructure error into a model score."""
    results = {}
    for line in output.read_text().splitlines():
        row = json.loads(line)
        name = row['_ng_task_id']['task_id']
        if (name not in TASKS or name in results or row['mask_sample'] or row['failure_kind']
                or row['verifier_return_code'] != 0):
            raise ValueError(f'Unexpected or incomplete rollout for {name}')
        grade = json.loads((Path(row['verifier_logs_dir']) / 'orders.json').read_text())
        checks = list(grade['by_job'].values())
        if (len(checks) != 15 or grade['total'] != 15 or any(type(x) is not bool for x in checks)
                or grade['correct'] != sum(checks) or not isclose(row['reward'], sum(checks) / 15)):
            raise ValueError(f'Inconsistent verifier output for {name}')
        if not model and not all(checks):
            raise ValueError(f'The reference solution failed on {name}')
        results[name] = sum(checks)
    if set(results) != set(TASKS):
        raise ValueError('Incomplete run. Inspect the failure log and the run summary.')
    return {'source': PIN, 'mode': 'Terminus 2' if model else 'reference', 'requested_model': model,
            'correct_by_condition': results, 'correct': sum(results.values()), 'decisions': 75, 'jobs': 15}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path, help='new output directory')
    parser.add_argument('--model', help='local Ollama model name. Omit to check the reference answers.')
    parser.add_argument('--capture-calls', action='store_true',
                        help='save local model requests and responses for Gym health checks')
    args = parser.parse_args()
    if args.capture_calls and not args.model:
        parser.error('Call capture requires a model run.')
    gym = Path.cwd() / '.venv/bin/gym'
    if not gym.is_file():
        parser.error('Run in the Gym checkout using the environment in the README')
    out = args.destination.resolve()
    out.mkdir(mode=0o700, parents=True)
    output = out / 'rollouts.jsonl'
    with tempfile.TemporaryDirectory(prefix='workgrade-') as tmp:
        root = Path(tmp)
        env = dict(os.environ, NEMO_GYM_DATASETS_DIR=str(root / 'pull'))
        subprocess.run([gym, 'dataset', 'pull', PIN], env=env, check=True)
        folders = [f.parent for f in (root / 'pull').glob('*/manifest.toml')]
        if len(folders) != 1:
            raise ValueError('The Workgrade pull should yield exactly one dataset')
        target = root / NAME
        stage(folders[0], target)
        command = ['dataset', 'validate', target]
        if args.model:
            command = ['eval', 'run', target, '--agent', 'terminus_2_sandboxed_agent',
                       '--model-type', 'vllm_model', '--model', args.model,
                       '--model-url', 'http://127.0.0.1:11434/v1', '--model-api-key', 'local']
        with terminal(target, args.model) as volume:
            options = deployment(target, volume, out / 'calls' if args.capture_calls else None)
            subprocess.run([gym, *command, *options, '--concurrency', '1', '--output', output],
                           env=env, check=True)
    summary = check(output, args.model)
    text = json.dumps(summary, indent=2)
    (out / 'workgrade.json').write_text(text + '\n')
    print(text)


if __name__ == '__main__':
    main()
