"""Check three local file-agent runs against the published study. No model or network required."""

import json
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1] / 'studies' / 'record-changes' / 'context-study.json'
STUDY_HASH = '59074911d702286c33230977a3bf5c3c958a6ebc88eb5381af7c6aa88dc014ef'
EXAMPLE_HASH = '73d50078b560f52f3d4b6c872085d877002eb8cd3ab8fa4ee504aca8c73167d4'
CONDITIONS = ('single', 'history', 'reverse', 'update', 'exceptions')


def read(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f'Unexpected bytes in {path.name}')
    return data


def other_reading(packet, name):
    version = packet['versions'][name]
    if name == 'exceptions':
        return None
    latest = max(
        (note for note in version['notes'] if note['account'] == packet['account']
         and note['day'] <= packet['due'] and note['status'] == 'approved'),
        key=lambda item: item['day'],
    )
    pages = 3 * (46 - latest['value']) - 5
    return [latest['code'], pages, 'standard' if pages <= 100 else 'oversize']


def replay():
    spec = spec_from_file_location('workgrade_grader', HERE.parent / 'harbor' / 'verify.py')
    grader = module_from_spec(spec)
    spec.loader.exec_module(grader)
    tasks = json.loads(read(STUDY, STUDY_HASH))['tasks']
    packet, = [task for task in tasks if task['skill'] == 'law06']
    data = read(HERE / 'qwen-example.jsonl', EXAMPLE_HASH)
    rows = [json.loads(line) for line in data.splitlines()]
    batches = {(row['run'], row['condition']): row for row in rows}
    if len(batches) != len(rows) or set(batches) != {
        (run, name) for run in (1, 2, 3) for name in CONDITIONS
    }:
        raise ValueError('Expected three runs of all five conditions')

    report = []
    for run in (1, 2, 3):
        counts, missed, edits = {}, {}, []
        without = alternative = 0
        for name in CONDITIONS:
            row = batches[run, name]
            key = {task['skill']: task['versions'][name]['expected'] for task in tasks}
            actual = row['submitted']
            outcomes = grader.grade(json.dumps(actual), key)
            counts[name] = sum(outcomes.values())
            if len(key) != 15 or set(actual) != set(key) or counts[name] != row['correct']:
                raise ValueError(f'Could not reproduce run {run}, {name}')
            missed[name] = sorted(job for job in key if not outcomes[job])
            without += counts[name] - outcomes['law06']
            if not outcomes['law06'] and actual['law06'] == other_reading(packet, name):
                alternative += 1
            if 'first_write' in row:
                earlier = row['first_write']
                grades = grader.grade(json.dumps(earlier), key)
                edits.append({
                    'condition': name, 'first': sum(grades.values()), 'last': counts[name],
                    'changed': sorted(job for job in key if earlier[job] != actual[job]),
                })
        total = sum(counts.values())
        report.append({
            'run': run, 'by_condition': counts, 'missed': missed, 'correct_of_75': total,
            'allow_either_reading_of_75': total + alternative, 'without_packet_of_70': without,
            'revisions': edits,
        })
    return report


if __name__ == '__main__':
    print(json.dumps(replay(), indent=2))
