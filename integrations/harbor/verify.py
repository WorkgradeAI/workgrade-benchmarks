"""Grade each order against the answer key from the signed study."""
import json
from pathlib import Path
import re


def parse(text):
    def unsupported(_value):
        raise ValueError('Non-JSON number')

    def unique(rows):
        result = {}
        for name, value in rows:
            if name in result:
                raise ValueError('Repeated key')
            result[name] = value
        return result

    body = re.sub(r'^```(?:json)?\s*([\s\S]*?)\s*```$', r'\1', text.strip(), flags=re.I)
    try:
        obj = json.loads(body, parse_constant=unsupported, object_pairs_hook=unique)
    except (ValueError, RecursionError):
        return {}
    return obj if isinstance(obj, dict) else {}


def grade(text, key):
    answer = parse(text)
    if answer.keys() - key.keys():
        answer = {}
    earned = {}
    for job, expected in key.items():
        row = answer.get(job)
        # Explicitly exclude booleans. Python otherwise considers True equal to 1.
        valid = (
            isinstance(row, list) and len(row) == 3
            and isinstance(row[0], str) and isinstance(row[2], str)
            and (row[1] is None or (
                type(row[1]) in (int, float) and abs(row[1]) <= 2**53 - 1
                and row[1] == int(row[1])
            ))
        )
        earned[job] = bool(valid and row == expected)
    return earned


if __name__ == '__main__':
    response = Path('/app/answer.json')
    try:
        text = response.read_text(encoding='utf-8') if response.is_file() else ''
    except (OSError, UnicodeError):
        text = ''
    expected = json.loads(Path('/tests/expected.json').read_text())
    outcomes = grade(text, expected)
    total = len(outcomes)
    correct = sum(outcomes.values())
    logs = Path('/logs/verifier')
    logs.mkdir(exist_ok=True, parents=True)
    logs.joinpath('orders.json').write_text(json.dumps({
        'correct': correct, 'total': total, 'by_job': outcomes
    }, indent=2) + '\n')
    logs.joinpath('reward.txt').write_text(str(correct / total) + '\n')
    print(f'{correct}/{total} work orders correct.')
