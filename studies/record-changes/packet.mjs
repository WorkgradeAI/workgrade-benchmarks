// Recount the signed responses under two hypothetical treatments of law06.
// This uses the original grade everywhere else and never rewrites the study.
import './check.mjs';
import { readFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { strict as assert } from 'node:assert';
import { isDeepStrictEqual } from 'node:util';

const raw = await readFile(new URL('./context-study.json', import.meta.url));
assert.equal(createHash('sha256').update(raw).digest('hex'),
  '59074911d702286c33230977a3bf5c3c958a6ebc88eb5381af7c6aa88dc014ef');
const { tasks, calls, conditions, models } = JSON.parse(raw);
const job = tasks.find(t => t.skill === 'law06');
assert(job.brief.includes('Remove 5 duplicates and the restricted pages per copy.'));
const alternatives = new Map();
for (const [version, v] of Object.entries(job.versions)) {
  if (version === 'exceptions') {
    assert.equal(v.exception, 'withdrawn');
    assert.deepEqual(v.expected, ['none', null, 'ask']);
    continue;
  }
  const active = v.notes.filter(n =>
    n.account === job.account && n.status === 'approved' && n.day <= job.due
  ).sort((a, b) => b.day - a.day)[0];
  const calculate = removed => {
    const pages = 3 * (46 - active.value) - removed;
    return [active.code, pages, pages <= 100 ? 'standard' : 'oversize'];
  };
  assert.deepEqual(calculate(3 * 5), v.expected);
  alternatives.set(version, calculate(5));
}
const version = c => ['repeat2', 'repeat3'].includes(c.variant) ? 'history' : c.variant;
const row = c => c.grades.find(g => g.skill === job.skill);
const applies = c => alternatives.has(version(c));
const other = c => applies(c) && !row(c).format_error && isDeepStrictEqual(
  row(c).value, alternatives.get(version(c)));
const returned = calls.filter(c => c.grades);
const relevant = returned.filter(applies);
const matches = relevant.filter(other);
assert.deepEqual([relevant.length, relevant.filter(c => row(c).passed).length,
  matches.length, relevant.filter(c => row(c).format_error).length], [175, 152, 11, 7]);
assert(matches.every(c => !row(c).passed));
const setups = new Set(matches.map(c => JSON.stringify([c.model, c.effort])));
assert.equal(setups.size, 5);
console.table(matches.map(c => ({ setup: c.model, effort: c.effort,
  condition: c.variant, answer: JSON.stringify(row(c).value) })));
console.table(conditions.filter(k => k !== 'exceptions').map(condition => {
  const group = relevant.filter(c => c.variant === condition);
  return { condition, total: group.length, key: group.filter(c => row(c).passed).length,
    alternate: group.filter(other).length, remainder: group.filter(c => !row(c).passed && !other(c)).length };
}));

const get = (model, k) => returned.find(c => c.model === model && c.variant === k);
const count = (treatment) => {
  const keep = g => treatment !== 'exclude' || g.skill !== job.skill;
  const pass = (c, g) => g.passed || (treatment === 'either' && g.skill === job.skill && other(c));
  let correct = 0, total = 0, both = 0, lost = 0, gained = 0, neither = 0, mixed = 0;
  for (const c of returned) {
    for (const g of c.grades.filter(keep)) {
      total++;
      if (pass(c, g)) correct++;
    }
  }
  for (const { id } of models) {
    const [h, r, b, c] = ['history', 'reverse', 'repeat2', 'repeat3'].map(k => get(id, k));
    if (!h) continue;
    for (const g of h.grades.filter(keep)) {
      const success = call => {
        assert.equal(h.effort, call.effort);
        return pass(call, call.grades.find(x => x.skill === g.skill));
      };
      if (r) {
        const before = success(h), after = success(r);
        if (before && after) both++;
        else if (before) lost++;
        else if (after) gained++;
        else neither++;
      }
      if (b && c) {
        assert(h.prompt_sha256 === b.prompt_sha256 && h.prompt_sha256 === c.prompt_sha256);
        if (new Set([h, b, c].map(success)).size > 1) mixed++;
      }
    }
  }
  return { treatment, correct, total, history: both + lost, reverse: both + gained,
    pairs: both + lost + gained + neither, both, lost, gained, neither, mixed };
};
const rows = ['original', 'either', 'exclude'].map(count);
assert.deepEqual(rows.map(r => [r.correct, r.total, r.both, r.lost, r.gained, r.neither, r.mixed]), [
  [2786, 3075, 384, 12, 11, 28, 7],
  [2797, 3075, 387, 11, 9, 28, 5],
  [2609, 2870, 361, 10, 8, 27, 4],
]);
console.table(rows);
console.table([...setups].map(key => {
  const [setup, effort] = JSON.parse(key);
  const group = returned.filter(c => c.model === setup && c.effort === effort);
  const grades = group.flatMap(c => c.grades);
  const original = grades.filter(g => g.passed).length;
  const extra = group.filter(other).length;
  return { setup, effort, original, extra, either: original + extra, decisions: grades.length };
}));
