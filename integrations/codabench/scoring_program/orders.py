"""Grade each order against the answer key from the signed study."""

import json
import re


def parse(text):
    def unsupported(_value):
        raise ValueError("Non-JSON number")

    def unique(rows):
        result = {}
        for name, value in rows:
            if name in result:
                raise ValueError("Repeated key")
            result[name] = value
        return result

    body = re.sub(r"^```(?:json)?\s*([\s\S]*?)\s*```$", r"\1", text.strip(), flags=re.I)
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
            isinstance(row, list)
            and len(row) == 3
            and isinstance(row[0], str)
            and isinstance(row[2], str)
            and (
                row[1] is None
                or (
                    type(row[1]) in (int, float)
                    and abs(row[1]) <= 2**53 - 1
                    and row[1] == int(row[1])
                )
            )
        )
        earned[job] = bool(valid and row == expected)
    return earned
