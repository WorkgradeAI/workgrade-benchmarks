"""Local contract tests. No model, Docker daemon or external service required."""

import json
import tempfile
import unittest
from pathlib import Path

from replay import replay
from run import NAME, TASKS, check, deployment, stage


class AdapterTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.rows = []
        self.output = self.root / 'rollouts.jsonl'
        for task in TASKS:
            folder = self.root / task
            folder.mkdir()
            (folder / 'orders.json').write_text(json.dumps({
                'by_job': {str(i): True for i in range(15)}, 'total': 15, 'correct': 15}))
            self.rows.append({'_ng_task_id': {'task_id': task}, 'mask_sample': False, 'failure_kind': None,
                              'reward': 1.0, 'verifier_return_code': 0, 'verifier_logs_dir': str(folder)})

    def grade(self, model=None):
        self.output.write_text(''.join(json.dumps(r) + '\n' for r in self.rows))
        return check(self.output, model)

    def test_full_reference(self):
        self.assertEqual(self.grade()['correct'], 75)

    def test_one_mistake_in_a_model_run(self):
        job = self.root / TASKS[2] / 'orders.json'
        result = json.loads(job.read_text())
        result['by_job']['1'] = False
        result['correct'] = 14
        job.write_text(json.dumps(result))
        self.rows[2]['reward'] = 14 / 15
        self.assertEqual(self.grade('example')['correct'], 74)
        with self.assertRaises(ValueError):
            self.grade()

    def test_missing_and_duplicate(self):
        original = self.rows.pop()
        with self.assertRaises(ValueError):
            self.grade('example')
        self.rows.append(self.rows[0])
        with self.assertRaises(ValueError):
            self.grade('example')
        self.rows[-1] = original
        self.assertEqual(self.grade()['decisions'], 75)

    def test_inconsistent_output(self):
        for key, value in (('verifier_return_code', 1), ('mask_sample', True),
                           ('failure_kind', 'timeout'), ('reward', 0.3)):
            row = self.rows[0]
            previous = row[key]
            row[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.grade('example')
            row[key] = previous

    def test_no_substitute_tasks(self):
        with self.assertRaises(ValueError):
            stage(self.root, self.root / NAME)
        self.assertFalse((self.root / 'dataset.toml').exists())

    def test_runtime_has_no_network(self):
        target = self.root / NAME
        target.mkdir()
        for volume in (None, 'example'):
            args = deployment(target, volume)
            self.assertEqual(args[:3], ['--sandbox', 'docker', '--config'])
            yaml = Path(args[-1]).read_text()
            self.assertIn('network: "none"', yaml)
            self.assertEqual(':/opt/wg-terminal:ro' in yaml, volume is not None)
            self.assertEqual((target / 'dataset.toml').read_text().count('[gym.tasks.'), len(TASKS))
            self.assertNotIn('observability_enabled', yaml)

    def test_optional_local_call_capture(self):
        target = self.root / NAME
        target.mkdir()
        captures = self.root / 'local checks' / 'calls'
        args = deployment(target, 'example', captures)
        yaml = Path(args[-1]).read_text()
        self.assertIn('network: "none"', yaml)
        self.assertIn('model_call_capture_servers: ["policy_model"]', yaml)
        self.assertIn(json.dumps(str(captures.resolve())), yaml)

    def test_replay(self):
        report = replay()
        self.assertEqual([r['correct_of_75'] for r in report], [65, 68, 71])
        self.assertEqual([r['without_packet_of_70'] for r in report], [64, 67, 70])
        self.assertEqual([r['allow_either_reading_of_75'] for r in report], [68, 72, 75])
        self.assertEqual(report[1]['revisions'], [
            {'condition': 'update', 'first': 14, 'last': 11, 'changed': ['ext26', 'fin01', 'gap04']}
        ])
        self.assertEqual(report[2]['revisions'], [
            {'condition': 'exceptions', 'first': 14, 'last': 15, 'changed': ['con03']}
        ])


if __name__ == '__main__':
    unittest.main()
