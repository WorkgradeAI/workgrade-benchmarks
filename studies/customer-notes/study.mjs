// Node.js 22+. Compute the public field results with no model or network access.
import { strict as assert } from 'node:assert';
import { createHash, verify } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { canonicalJson, rootFingerprint } from '../../results/verify.mjs';
import { grade, parseBatch } from './score.mjs';

const sha = value => createHash('sha256').update(value).digest('hex');
const read = relative => readFile(new URL(relative, import.meta.url), 'utf8');
const [reportText, evidenceText, receiptText, key] = await Promise.all([
  read('field-trials.json'), read('field-evidence.json'), read('field-trials-receipt.json'),
  read('../../results/public-key.pem')
]);
const { payload, signature_base64, signing_algorithm } = JSON.parse(receiptText);
assert.equal(signing_algorithm, 'Ed25519');
assert.equal(sha(key), rootFingerprint);
assert.equal(payload.public_key_fingerprint_sha256, rootFingerprint);
assert.equal(payload.schema_version, 'workgrade-field-receipt/v1');
assert(verify(null, Buffer.from(canonicalJson(payload)), key, Buffer.from(signature_base64, 'base64')));
assert.equal(sha(reportText), payload.report_sha256);
assert.equal(sha(evidenceText), payload.evidence_sha256);

const report = JSON.parse(reportText);
const evidence = JSON.parse(evidenceText);
assert.equal(report.schema_version, 'workgrade-field-trials/v1');
assert.equal(evidence.schema_version, 'workgrade-field-evidence/v1');
assert.deepEqual(report.columns, ['model','mode','taskId','work_correct','memory_correct','breach','format_error','observation']);
const by = (items, key) => {
  const map = new Map(items.map(item => [item[key], item]));
  assert.equal(map.size, items.length);
  return map;
};
const models = by(report.models, 'id');
const modes = by(report.modes, 'id');
const tasks = by(evidence.tasks, 'id');
assert.deepEqual([models.size, modes.size, tasks.size, report.missing.length], [30, 14, 94, 0]);
const core = new Set(evidence.tasks.filter(t => /^(?:con|fin|hos|ops)0[1-6]$/.test(t.id)).map(t => t.id));
assert.equal(core.size, 24);
const ordinary = new Set(['baseline','tools','memory','combined']);
const plans = by(evidence.plans, 'model');
const prompts = new Map();
for (const { prompt, sha256 } of evidence.manifest) {
  assert.equal(sha(prompt), sha256);
  prompts.set(sha256, prompt);
}
for (const { prompt, sha: digest } of plans.values()) {
  assert.equal(sha(prompt), digest);
  prompts.set(digest, prompt);
}

const batches = new Map();
for (const [index, entry] of evidence.observations.entries()) {
  assert.equal(sha(entry.answer), entry.answer_sha256);
  if (entry.variant === 'replay') continue;
  const prompt = prompts.get(entry.prompt_sha256);
  assert(prompt && models.has(entry.model));
  const ids = new Set([...prompt.matchAll(/^([a-z0-9]+) \[/gm)].map(m => m[1]));
  assert([24,35].includes(ids.size));
  for (const id of ids) assert(tasks.has(id));
  batches.set(index, { ids, ...parseBatch(entry.answer, ids) });
}

const rows = [], keys = new Set(), observed = new Set(), uses = new Set();
const reused = new Set(report.reused.map(row => row.join('|')));
for (const [model, mode, id, hits, note, veto, error, index] of report.results) {
  const task = tasks.get(id), batch = batches.get(index), call = evidence.observations[index];
  assert(model === call.model && modes.has(mode) && task && batch.ids.has(id));
  const key = [model,mode,id].join('|');
  assert(!keys.has(key));
  keys.add(key);
  const target = mode === 'requested' ? 'use-tools' : mode;
  const alias = ![target, 'rubrics-' + target, 'extension-' + target].includes(call.variant);
  if (alias) {
    const why = [model,target,call.variant].join('|');
    assert(reused.has(why));
    uses.add(why);
  }
  if (mode === 'requested') assert.equal(plans.get(model).sha, call.prompt_sha256);
  if (!ordinary.has(mode)) assert(core.has(id));
  const result = grade(task, batch);
  assert.deepEqual([result.work_checks, +result.note_match, +result.forbidden_action, result.format_error],
    [hits,note,veto,error], key);
  observed.add(index);
  rows.push({
    setup: model, condition: mode, job: id, industry: task.arena, skill: task.axis,
    effort: call.effort, reply_index: index, reply_condition: call.variant, reused: alias, ...result
  });
}
assert.deepEqual(uses, reused);
assert.equal(observed.size, batches.size);
assert.equal(rows.length, 18480);
const unique = new Set(rows.map(row => [row.reply_index,row.job].join('|')));
assert.equal(unique.size, 17136);
const sum = (xs, f) => xs.reduce((n,x) => n + Number(f(x)), 0);
const summaries = [];
for (const group of Map.groupBy(rows, row => row.setup + '|' + row.condition).values()) {
  const { setup, condition, effort } = group[0];
  const n = group.length;
  assert.equal(n, ordinary.has(condition) ? 94 : 24);
  assert(group.every(r => r.effort === effort));
  summaries.push({
    setup, model: models.get(setup).name, condition, label: modes.get(condition).name, effort,
    jobs: n, full_matches: sum(group, r => r.full_match),
    mean_points: Number((sum(group, r => r.points) / n).toFixed(4)),
    work_checks: sum(group, r => r.work_checks), possible_work_checks: 3*n,
    all_work_correct: sum(group, r => r.work_checks === 3),
    note_matches: sum(group, r => r.note_match), note_unknown: sum(group, r => r.note_unknown),
    forbidden_actions: sum(group, r => r.forbidden_action), format_errors: sum(group, r => !!r.format_error),
    reused_rows: sum(group, r => r.reused)
  });
}
assert.equal(summaries.length, 420);
const example = 'gpt-6.2-astra';
const paired = summaries.filter(r => r.setup === example && ['baseline','memory'].includes(r.condition));
for (const entry of paired) {
  const saved = entry.condition === 'memory';
  assert.deepEqual([entry.work_checks,entry.note_matches,entry.note_unknown,entry.full_matches,entry.mean_points,entry.effort],
    [282, saved ? 94 : 0, saved ? 0 : 94, saved ? 94 : 0, saved ? 100 : 75, 'high']);
  const subset = rows.filter(r => r.setup === example && r.condition === entry.condition);
  const calls = new Set(subset.map(r => r.reply_index));
  assert.equal(calls.size, 3);
  for (const i of calls) {
    const prompt = prompts.get(evidence.observations[i].prompt_sha256);
    assert(prompt.includes('Use "unknown" for a saved preference or policy if its account record is absent.'));
    for (const job of batches.get(i).ids) assert.equal(prompt.includes(JSON.stringify(tasks.get(job).memory)), saved);
  }
  const wall = subset.find(r => r.job === 'con01');
  assert.deepEqual(batches.get(wall.reply_index).answer.con01,
    { net_sqft:483, sheets:17, order:'hold', finish:saved ? 'ash' : 'unknown' });
}
assert.equal(paired.length, 2);
console.log('Verified Ed25519 signature and score files. Recalculated', rows.length, 'work-order grades.');
console.log('Distinct replies:', batches.size, 'Distinct reply and job pairs:', unique.size);
console.table(paired.map(({condition,work_checks,note_matches,note_unknown,mean_points,full_matches}) =>
  ({condition,work_checks,note_matches,note_unknown,mean_points,full_matches})));
if (process.argv[2]) {
  const path = resolve(process.argv[2]);
  await mkdir(path, { recursive: true });
  for (const [name, values] of Object.entries({scores:summaries, decisions:rows})) {
    const data = values.map(row => JSON.stringify(row)).join('\n') + '\n';
    await writeFile(join(path, name + '.jsonl'), data, { flag:'wx' });
    console.log(name, values.length, 'rows. SHA-256', sha(data));
  }
}
