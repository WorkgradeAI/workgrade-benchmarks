// Reproduce the paired comparisons in the December 2026 Workgrade report.
import { strict as assert } from 'node:assert';
import { readFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import './check.mjs';

const load = file => readFile(new URL(file, import.meta.url), 'utf8');
const raw = await load('context-study.json');
const { payload } = JSON.parse(await load('research-receipt.json'));
assert.equal(createHash('sha256').update(raw).digest('hex'), payload.study_sha256);
const { tasks, models, calls } = JSON.parse(raw);
const jobs = tasks.map(t => t.skill);
for (const t of tasks) {
  assert.deepEqual(t.versions.history.notes.toReversed(), t.versions.reverse.notes);
  assert.deepEqual(t.versions.history.expected, t.versions.reverse.expected);
}

const get = (id, variant) => calls.find(c => c.model === id && c.variant === variant);
const order = [], counts = { both: 0, lost: 0, gained: 0, neither: 0 };
const repeats = { all: 0, mixed: 0, none: 0 };
const approvals = { defer: [0, 0], active: [0, 0] };
const grade = (call, job) => call.grades.find(g => g.skill === job).passed;
for (const { id } of models) {
  const exception = get(id, 'exceptions');
  if (exception.grades) {
    for (const t of tasks) {
      const target = t.versions.exceptions.expected;
      const row = target[2] === 'ask' ? approvals.defer : approvals.active;
      row[0] += Number(grade(exception, t.skill));
      row[1]++;
    }
  }
  const h = get(id, 'history'), r = get(id, 'reverse');
  if (h.grades && r.grades) {
    assert.equal(h.effort, r.effort);
    const row = { setup: id, effort: h.effort, both: 0, lost: 0, gained: 0, neither: 0 };
    for (const job of jobs) {
      const a = grade(h, job), b = grade(r, job);
      const group = a ? (b ? 'both' : 'lost') : (b ? 'gained' : 'neither');
      counts[group]++;
      row[group]++;
    }
    order.push(row);
  }
  const history = [h, get(id, 'repeat2'), get(id, 'repeat3')];
  if (history.every(c => c.grades)) {
    assert(history.every(c => c.prompt_sha256 === h.prompt_sha256 && c.effort === h.effort));
    for (const job of jobs) {
      const n = history.filter(c => grade(c, job)).length;
      repeats[n === 3 ? 'all' : n === 0 ? 'none' : 'mixed']++;
    }
  }
}
assert.deepEqual(counts, { both: 384, lost: 12, gained: 11, neither: 28 });
assert.deepEqual(repeats, { all: 393, mixed: 7, none: 35 });
assert.deepEqual(approvals, { defer: [258, 300], active: [134, 150] });
console.table(order);
console.log({
  pairedSetups: order.length,
  setupsWithChanges: order.filter(r => r.lost + r.gained > 0).length,
  order: counts, repeats, approvals,
});
