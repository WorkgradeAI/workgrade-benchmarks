// Node 22+, local files only. Recompute the decisions in this published snapshot.
import { readFile } from 'node:fs/promises';
import { createHash, verify } from 'node:crypto';
import { strict as assert } from 'node:assert';
import { canonicalJson, rootFingerprint } from '../../results/verify.mjs';

const load = name => readFile(new URL(name, import.meta.url), 'utf8');
const sha = s => createHash('sha256').update(s).digest('hex');
const [raw, receipt, key] = await Promise.all([
  load('context-study.json'), load('research-receipt.json'), load('../../results/public-key.pem'),
]);
const { payload, signing_algorithm, signature_base64 } = JSON.parse(receipt);
assert.equal(signing_algorithm, 'Ed25519');
assert.equal(payload.schema_version, 'workgrade-research-receipt/v1');
assert.equal(sha(key), rootFingerprint);
assert.equal(payload.public_key_fingerprint_sha256, rootFingerprint);
assert(verify(null, Buffer.from(canonicalJson(payload)), key, Buffer.from(signature_base64, 'base64')));
assert.equal(sha(raw), payload.study_sha256);

const data = JSON.parse(raw);
assert.equal(data.schema_version, 'workgrade-context-study/v1');
const skills = new Map(data.tasks.map(t => [t.skill, t]));
const seen = new Set();
const report = Object.fromEntries(data.conditions.map(k => [k, { returned: 0, missing: 0, decisions: 0, exact: 0, format_errors: 0 }]));
const promptIds = new Map();
const modelNames = new Set(data.models.map(m => m.id));
for (const c of data.calls) {
  const k = c.model + '|' + c.variant;
  assert(modelNames.has(c.model) && !seen.has(k));
  seen.add(k);
  assert.equal(sha(data.prompts[c.prompt_sha256]), c.prompt_sha256);
  const version = ['repeat2', 'repeat3'].includes(c.variant) ? 'history' : c.variant;
  if (promptIds.has(version)) assert.equal(c.prompt_sha256, promptIds.get(version));
  promptIds.set(version, c.prompt_sha256);
  const row = report[c.variant];
  if (!c.grades) {
    assert(!c.answer);
    row.missing++;
    continue;
  }
  row.returned++;
  assert.equal(sha(c.answer), c.answer_sha256);
  const content = c.answer.trim().replace(/^```(?:json)?\s*([\s\S]*?)\s*```$/i, '$1');
  let obj;
  try { obj = JSON.parse(content); }
  catch { obj = null; }
  if (obj !== null) {
    assert.equal(typeof obj, 'object');
    assert(!Array.isArray(obj) && Object.keys(obj).every(id => skills.has(id)));
  }
  assert.equal(c.grades.length, skills.size);
  assert.deepEqual(new Set(c.grades.map(g => g.skill)), new Set(skills.keys()));
  for (const g of c.grades) {
    const answer = obj?.[g.skill] ?? null;
    assert.deepEqual(answer, g.value);
    const expected = skills.get(g.skill).versions[version].expected;
    const valid = Array.isArray(answer) && answer.length === 3 &&
      typeof answer[0] === 'string' && typeof answer[2] === 'string' &&
      (Number.isSafeInteger(answer[1]) || answer[1] === null);
    assert.equal(g.format_error, obj === null ? 'invalid_json' : valid ? null : 'invalid_row');
    const checks = expected.map((value, index) => valid && answer[index] === value);
    assert.deepEqual(checks, [g.source, g.amount, g.action]);
    assert.equal(g.passed, checks.every(Boolean));
    row.decisions++;
    row.exact += Number(g.passed);
    row.format_errors += Number(!valid);
  }
}
assert.equal(seen.size, modelNames.size * data.conditions.length);
assert.equal(seen.size, data.totals.planned);
assert.equal(promptIds.size, new Set(promptIds.values()).size);
for (const k of Object.keys(report.single)) {
  assert.equal(Object.values(report).reduce((n, row) => n + row[k], 0), data.totals[k]);
}
console.table(report);
console.log('Verified the signature, study digest, prompts, responses and all', data.totals.decisions, 'decision grades.');
// Compare pass/fail within a model and job, keeping the prompt and effort fixed.
const repeated = new Map();
for (const c of data.calls) {
  if (!['history', 'repeat2', 'repeat3'].includes(c.variant) || !c.grades) continue;
  const k = JSON.stringify([c.model, c.effort, c.prompt_sha256]);
  if (!repeated.has(k)) repeated.set(k, []);
  repeated.get(k).push(new Map(c.grades.map(g => [g.skill, g.passed])));
}
const triples = [...repeated.values()].filter(rows => rows.length === 3);
const totals = grades => [...grades.values()].filter(Boolean).length;
const changed = triples.filter(rows => new Set(rows.map(totals)).size > 1).length;
const flips = triples.reduce((sum, rows) => sum + [...skills.keys()].filter(skill =>
  new Set(rows.map(r => r.get(skill))).size > 1).length, 0);
console.log({ completeSetups: triples.length, scoresChanged: changed,
  matchedDecisions: triples.length * skills.size, passFailChanged: flips });
