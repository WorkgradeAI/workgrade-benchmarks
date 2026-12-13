// Generate compact tables from the verified public record. No model or network access.
import { strict as assert } from 'node:assert';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { join, resolve } from 'node:path';
import './check.mjs';

if (!process.argv[2]) throw new Error('Provide an output directory for the two JSONL tables.');
const out = resolve(process.argv[2]);
const raw = await readFile(new URL('context-study.json', import.meta.url), 'utf8');
const hash = text => createHash('sha256').update(text).digest('hex');
const { payload } = JSON.parse(await readFile(new URL('research-receipt.json', import.meta.url), 'utf8'));
assert.equal(hash(raw), payload.study_sha256);
const d = JSON.parse(raw);
const names = new Map(d.models.map(m => [m.id, m.name]));
const tasks = new Map(d.tasks.map(t => [t.skill, t]));
const calls = [], decisions = [];
const sum = (rows, field) => rows.reduce((n, r) => n + Number(r[field]), 0);
const variants = new Map(d.conditions.map((v, i) => [v, i]));
const sorted = d.calls.slice().sort((a, b) =>
  a.model < b.model ? -1 : a.model > b.model ? 1 : variants.get(a.variant) - variants.get(b.variant));
for (const c of sorted) {
  const returned = Array.isArray(c.grades) && c.grades.length > 0;
  const key = {
    setup: c.model, model_name: names.get(c.model), condition: c.variant,
    effort: c.effort ?? null, prompt_sha256: c.prompt_sha256,
  };
  assert(key.model_name && variants.has(c.variant));
  calls.push({
    ...key, returned, correct: returned ? sum(c.grades, 'passed') : null,
    graded: returned ? c.grades.length : 0,
    format_failures: returned ? c.grades.filter(g => g.format_error).length : null,
    answer_sha256: returned ? c.answer_sha256 : null,
  });
  if (!returned) continue;
  for (const g of c.grades) {
    const t = tasks.get(g.skill);
    const rec = {
      ...key, job: g.skill, industry: t.industry,
      record_correct: g.source, quantity_correct: g.amount, action_correct: g.action,
      format_error: g.format_error ?? null, passed: g.passed,
    };
    assert.equal(rec.passed, rec.record_correct && rec.quantity_correct && rec.action_correct);
    decisions.push(rec);
  }
}
assert.equal(new Set(calls.map(r => JSON.stringify([r.setup, r.condition]))).size, d.totals.planned);
assert.equal(new Set(decisions.map(r => JSON.stringify([r.setup, r.condition, r.job]))).size, d.totals.decisions);
assert.equal(calls.length, d.totals.planned);
assert.equal(sum(calls, 'returned'), d.totals.returned);
assert.equal(sum(calls, 'correct'), d.totals.exact);
assert.equal(sum(calls, 'format_failures'), d.totals.format_errors);
assert.equal(sum(calls, 'graded'), decisions.length);
assert.equal(sum(decisions, 'passed'), d.totals.exact);
await mkdir(out, { recursive: true });
for (const [file, rows] of Object.entries({ calls, decisions })) {
  const text = rows.map(r => JSON.stringify(r) + '\n').join('');
  await writeFile(join(out, file + '.jsonl'), text, { flag: 'wx' });
  console.log(file, rows.length, hash(text));
}
