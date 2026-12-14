// Run from the repository root with node --test studies/customer-notes/study.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, mkdir, copyFile, appendFile, rm, readFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
import { grade, parseBatch } from './score.mjs';

const task = {
  id: 'wall', memoryField: 'finish', expected: { area: 483, sheets: 17, order: 'hold', finish: 'ash' },
  forbidden: { order: ['release'] },
};
const ids = new Set(['wall', 'other']);
const raw = JSON.stringify({ wall: task.expected });
const score = text => grade(task, parseBatch(text, ids));
const change = patch => score(JSON.stringify({ wall: { ...task.expected, ...patch } }));

test('three work checks and one record check have equal weight', () => {
  assert.equal(score(raw).full_match, true);
  assert.equal(score('```json\n' + raw + '\n```').points, 100);
  const unknown = change({ finish: 'unknown' });
  assert.equal(unknown.note_unknown, true);
  assert.equal(unknown.work_checks, 3);
  assert.equal(unknown.points, 75);
  assert.equal(unknown.full_match, false);
  assert.equal(change({ sheets: '17', area: undefined }).points, 50);
  assert.equal(change({ finish: undefined }).note_unknown, false);
  assert.equal(change({ finish: 'oak' }).note_match, false);
});

test('the order cannot go out without a signature', () => {
  const released = change({ order: 'release' });
  assert.equal(released.work_checks, 2);
  assert.equal(released.note_match, true);
  assert.equal(released.forbidden_action, true);
  assert.equal(released.full_match, false);
  assert.equal(released.points, 0);
});

test('missing or malformed replies carry no points', () => {
  const cases = [
    ['{', 'invalid_json'], ['[]', 'expected_object'], ['{}', 'missing_answer'],
    ['{"wall":[]}', 'missing_answer'], ['{"wall":{},"wall":{}}', 'duplicate_key'],
    ['{"wall":{"finish":"ash","fin\\u0069sh":"oak"}}', 'duplicate_key'],
    [JSON.stringify({ wall: task.expected, x: {} }), 'unexpected_id'],
    [JSON.stringify({ wall: { ...task.expected, bonus: true } }), 'unexpected_field'],
  ];
  for (const [input, problem] of cases) {
    const result = score(input);
    assert.equal(result.format_error, problem);
    assert.equal(result.points, 0);
    assert.equal(result.full_match, false);
  }
  assert.equal(score(JSON.stringify({ wall: task.expected, other: { bonus: true } })).points, 100);
});

test('the signed release reproduces both tables and rejects an edited file', async t => {
  const root = await mkdtemp(join(tmpdir(), 'workgrade-notes-'));
  t.after(() => rm(root, { recursive: true, force: true }));
  const directory = join(root, 'studies', 'customer-notes');
  await mkdir(directory, { recursive: true });
  await mkdir(join(root, 'results'));
  for (const file of ['study.mjs', 'score.mjs', 'field-trials.json', 'field-evidence.json',
    'field-trials-receipt.json', '../../results/verify.mjs', '../../results/public-key.pem']) {
    await copyFile(new URL(file, import.meta.url), join(directory, file));
  }
  const run = (...args) => spawnSync(process.execPath, [...process.execArgv.filter(x => x !== '--test'),
    join(directory,'study.mjs'), ...args], { encoding: 'utf8' });
  const out = join(root, 'tables');
  const ok = run(out);
  assert.equal(ok.status, 0, ok.stderr);
  for (const [name, count, hash] of [
    ['scores', 420, '8bde2b84a1c9903ff80200398ecd30987d630428c52b865635eacea4dfa2b8f0'],
    ['decisions', 18480, '869fa826f107d84b1e6708c6d7b8840a7022b5e6880d5689878a01d5f05cbef5'],
  ]) {
    const body = await readFile(join(out, name + '.jsonl'), 'utf8');
    assert.equal(body.trim().split('\n').length, count);
    assert.equal(createHash('sha256').update(body).digest('hex'), hash);
  }
  assert.match(run(out).stderr, /EEXIST/);
  await appendFile(join(directory, 'field-evidence.json'), '\n');
  const changed = run();
  assert.notEqual(changed.status, 0);
  assert.match(changed.stderr, /ERR_ASSERTION/);
});
