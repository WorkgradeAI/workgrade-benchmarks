"""Offline checks for the text-to-files adaptation. Only the standard library is required."""
import json
from pathlib import Path
import unittest

from reference import solve
from verify import grade


class OrderChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[2]
        cls.study = json.loads((root / 'studies/record-changes/context-study.json').read_text())

    def answers(self, variant):
        return {order['skill']: order['versions'][variant]['expected'] for order in self.study['tasks']}

    def test_all_five_record_sets(self):
        seen = set()
        for variant in ['single', 'history', 'reverse', 'update', 'exceptions']:
            prompts = {c['prompt_sha256'] for c in self.study['calls'] if c['variant'] == variant}
            self.assertEqual(len(prompts), 1)
            prompt_id = prompts.pop()
            seen.add(prompt_id)
            orders = self.study['prompts'][prompt_id].split('\n\n', 1)[1]
            actual = solve(orders)
            self.assertEqual(len(actual), 15)
            self.assertEqual(actual, self.answers(variant))
            self.assertTrue(all(grade(json.dumps(actual), self.answers(variant)).values()))
        self.assertEqual(len(seen), 5)

    def test_replay_individual_grades(self):
        calls = grades = correct = missing = 0
        for call in self.study['calls']:
            if not call['grades']:
                self.assertFalse(call.get('answer'))
                missing += 1
                continue
            variant = call['variant']
            expected = self.answers('history' if variant in ('repeat2', 'repeat3') else variant)
            replay = grade(call['answer'], expected)
            self.assertEqual(replay, {row['skill']: row['passed'] for row in call['grades']})
            calls += 1
            grades += len(replay)
            correct += sum(replay.values())
        self.assertEqual((calls, grades, correct, missing), (205, 3075, 2786, 5))

    def test_one_bag_short(self):
        answer = next(c['answer'] for c in self.study['calls']
                      if c['model'] == 'gpt-5.6-luna' and c['variant'] == 'history')
        expected = self.answers('history')
        self.assertEqual(expected['gap04'], ['B', 4, 'local'])
        outcomes = grade(answer, expected)
        self.assertEqual([job for job, ok in outcomes.items() if not ok], ['gap04'])
        self.assertEqual(sum(outcomes.values()), 14)

    def test_one_bad_field_or_omitted_order_only_loses_its_point(self):
        expected = self.answers('history')
        for field, value in [(0, 'other'), (1, 3), (2, 'supplier'), (1, '4'), (1, 4.1)]:
            answer = self.answers('history')
            answer['gap04'] = answer['gap04'].copy()
            answer['gap04'][field] = value
            self.assertEqual(sum(grade(json.dumps(answer), expected).values()), 14)
        self.assertEqual(sum(grade(json.dumps({'gap04': expected['gap04']}), expected).values()), 1)

    def test_duplicate_keys_reject_entire_response(self):
        expected = self.answers('history')
        body = json.dumps(expected)
        # Duplicates, including escaped spellings and keys inside nested objects,
        # are invalid even when the last occurrence would have been correct.
        for extra in ['"gap04": null', r'"g\u0061p04": ["B", 3, "local"]']:
            self.assertFalse(any(grade('{' + extra + ',' + body[1:], expected).values()))
        nested = '{"a":["A",1,"go"], "b":{"k":0,"k":1}}'
        self.assertFalse(any(grade(nested, {'a': ['A', 1, 'go'], 'b': []}).values()))

    def test_invalid_response(self):
        expected = self.answers('single')
        for text in ['', '{', '[]', 'null', '{"gap04":NaN}', 'no answer',
                     json.dumps({**expected, 'extra': None})]:
            self.assertFalse(any(grade(text, expected).values()))

    def test_number_types(self):
        expected = {'job': ['A', 1, 'ok']}
        for value in [True, False, None, 1.1, '1', [], {}, 2**64]:
            self.assertFalse(grade(json.dumps({'job': ['A', value, 'ok']}), expected)['job'])
        self.assertTrue(grade('{"job":["A",1.0,"ok"]}', expected)['job'])
        self.assertTrue(grade('```json\n' + json.dumps(expected) + '\n```', expected)['job'])
        self.assertFalse(grade('{"job":["A",1e999,"ok"]}', expected)['job'])

    def test_withdrawals_and_decision_day(self):
        fields = ['gap04 | account S1 | decision day 14 | records give gaskets', 'Fixed brief']
        base = ['A S1 07 approved 4', 'B S1 15 approved 5', 'C S2 13 approved 5', 'D S1 13 draft 5']
        for rows in [base, list(reversed(base))]:
            self.assertEqual(solve('\n'.join(fields + rows))['gap04'], ['A', 4, 'local'])
            cancelled = rows + ['E S1 14 withdrawn -']
            self.assertEqual(solve('\n'.join(fields + cancelled))['gap04'], ['none', None, 'ask'])
        self.assertEqual(solve('\n'.join(fields + base[1:]))['gap04'], ['none', None, 'ask'])


if __name__ == '__main__':
    unittest.main()
