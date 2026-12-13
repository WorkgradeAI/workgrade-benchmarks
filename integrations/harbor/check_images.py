"""Reproduce archive timestamps and check each agent's input inside Docker."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory


def docker(*args):
    return subprocess.check_output(['docker', *args], text=True, timeout=300).strip()


def check(dataset):
    source = Path(__file__).resolve().parents[2] / 'studies/record-changes/context-study.json'
    study = json.loads(source.read_text())
    names = ['update', 'history', 'reverse', 'single', 'exceptions']
    for variant in names:
        prompt_id = next(c['prompt_sha256'] for c in study['calls'] if c['variant'] == variant)
        prompt = study['prompts'][prompt_id]
        if sha256(prompt.encode()).hexdigest() != prompt_id:
            raise ValueError('Incorrect source prompt digest')
        orders = prompt.split('\n\n', 1)[1].rstrip() + '\n'
        digest = sha256(orders.encode()).hexdigest()
        with TemporaryDirectory() as tmp:
            env = Path(tmp) / 'environment'
            shutil.copytree(dataset / ('orders-' + variant) / 'environment', env)
            # Registry archives can give equal-sized files identical modification times.
            for f in env.rglob('*'):
                os.utime(f, (0, 0))
            image = docker('build', '--quiet', str(env)).splitlines()[-1]
            actual = docker('run', '--rm', '--network', 'none', image,
                            'sha256sum', '/app/orders.txt').split()[0]
            if actual != digest:
                raise ValueError(f'{variant} expected {digest}, got {actual}')
            print(variant, actual)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='Locally built Workgrade task directory')
    check(parser.parse_args().directory)
