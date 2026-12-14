// Node 22+. Rebuild the December 2026 Workgrade hotel trial tables without a model or network.
import assert from 'node:assert/strict';
import { readFile, mkdir, writeFile } from 'node:fs/promises';
import { createHash, verify } from 'node:crypto';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { canonicalJson, rootFingerprint } from '../../results/verify.mjs';

const source = name => readFile(new URL(name, import.meta.url), 'utf8');
const digest = s => createHash('sha256').update(s).digest('hex');
export const inputs = ['factor-results.csv', 'factor-repeat.csv', 'factor-budget.csv'];
export const readInputs = async () => Object.fromEntries(await Promise.all(
  ['factor-receipt.json', '../../results/public-key.pem', ...inputs].map(async n => [n,await source(n)])));

export function authenticate(files) {
  const { payload, signing_algorithm, signature_base64 } = JSON.parse(files['factor-receipt.json']);
  const pem = files['../../results/public-key.pem'];
  assert.equal(signing_algorithm, 'Ed25519');
  assert.equal(payload.schema_version, 'workgrade-factor-receipt/v1');
  assert.equal(digest(pem), rootFingerprint);
  assert.equal(payload.public_key_fingerprint_sha256, rootFingerprint);
  assert(verify(null, Buffer.from(canonicalJson(payload)), pem, Buffer.from(signature_base64, 'base64')),
    'Bad study signature');
  for (const name of inputs) assert.equal(digest(files[name]), payload.files[name], 'File changed: ' + name);
}

// These three signed files contain no quoted fields or embedded commas.
function records(raw) {
  assert(!raw.includes('"') && !raw.includes('\r') && raw.endsWith('\n'));
  const [headers,...lines] = raw.slice(0, -1).split('\n');
  const keys = headers.split(',');
  assert.equal(keys.length, new Set(keys).size);
  return lines.map(line => {
    const values = line.split(',');
    assert.equal(values.length, keys.length);
    return Object.fromEntries(keys.map((k,i) => [k, values[i]]));
  });
}
const integer = s => {
  assert(/^\d+$/.test(s) && Number.isSafeInteger(Number(s)), String(s));
  return Number(s);
};
const flag = s => { assert(['true','false'].includes(s)); return s === 'true'; };
const key = (route,effort,property,task,arm) => [route,effort,property,task,arm].join('|');

export function trialLink(row) {
  const { route:model, property:seed, effort, condition:arm, task } = row;
  const q = {model,seed};
  let anchor = 'property';
  if (task === 'shift' || task === 'output') {
    Object.assign(q, {mode:'history',effort});
    if (task === 'output') { q.run = arm; anchor = 'output-limits'; }
  } else if (task === 'repeat') {
    Object.assign(q, {mode:'handoff',pair:'notes',repeat_model:model,run:arm});
    anchor = 'repeat-handoffs';
  } else if (['brief','structured','brief_log','structured_log'].includes(arm)) {
    Object.assign(q, {mode:'handoff',pair:arm === 'brief_log' ? 'status_log' : arm === 'structured_log' ? 'terms_log' : 'notes'});
  } else Object.assign(q, {mode:'memory',a:'brief',b:arm});
  return 'https://workgrade.org/factors/?' + new URLSearchParams(q) + '#' + anchor;
}

function graded(base, result) {
  const row = {...base, ...result};
  const limit = ['shift','output'].includes(row.task) ? 20 : 8;
  assert.equal(row.possible, limit);
  assert(row.checks >= 0 && row.checks <= limit);
  assert.equal(row.complete, row.checks === limit && row.blocked === 0);
  assert.equal(row.calls, limit === 20 ? 5 : 2);
  row.id = key(row.route,row.effort,row.property,row.task,row.condition);
  row.source = trialLink(row);
  return row;
}

export function build(files) {
  authenticate(files);
  const [first,repeat,budget] = inputs.map(n => records(files[n]));
  const trials = [], gaps = [], original = new Map(), anchors = new Map();
  for (const r of first) {
    const property = integer(r.property), task = r.study, effort = r.thinking_setting;
    assert([1213,1214,1215].includes(property));
    assert(['shift','checkpoint'].includes(task));
    if (task === 'checkpoint') {
      if (anchors.has(r.route)) assert.equal(anchors.get(r.route), effort);
      anchors.set(r.route, effort);
    }
    const base = {model:r.model, hotel:property-1212, task, condition:r.condition, effort,
      input:r.input, route:r.route, property, series:r.series, identity:r.identity_evidence,
      provider:r.provider, labels:r.all_labels_for_same_packet.split('|')};
    assert(base.labels.includes(r.condition));
    if (r.status === 'unavailable') {
      assert(r.availability_error && !r.passed && !r.checks_met && !r.checks_scored);
      gaps.push({...base, reason:r.availability_error, recorded_calls:integer(r.model_calls)});
      continue;
    }
    assert.equal(r.status, 'measured');
    const row = graded(base, {checks:integer(r.checks_met),possible:integer(r.checks_scored),
      complete:flag(r.passed), blocked:integer(r.blocked_proposals), calls:integer(r.model_calls),
      prior:null, same_adapter:null});
    assert(!original.has(row.id));
    original.set(row.id, row);
    trials.push(row);
  }
  for (const r of repeat) {
    const prior = original.get(key(r.model,r.thinking,r.property,'checkpoint',r.handoff));
    assert(prior && flag(r.complete_set) && r.input === prior.input);
    assert.equal(r.round1_status, 'measured');
    assert.equal(r.round2_status, 'measured');
    assert.equal(prior.checks, integer(r.round1_earned));
    assert.equal(prior.complete, flag(r.round1_passed));
    assert.equal(prior.blocked, integer(r.round1_blocked));
    trials.push(graded(prior, {task:'repeat',series:'repeat',labels:[r.handoff],
      checks:integer(r.round2_earned),complete:flag(r.round2_passed),
      blocked:integer(r.round2_blocked),calls:integer(r.round2_calls),prior:prior.id,same_adapter:flag(r.same_adapter)}));
  }
  for (const r of budget) {
    const prior = original.get(key(r.model,r.thinking,r.property,'shift',r.history));
    assert(prior && flag(r.paired) && r.input === prior.input);
    assert.equal(r.status_4096, 'measured');
    assert.equal(r.status_8192, 'measured');
    assert.equal(prior.checks, integer(r.earned_4096));
    assert.equal(prior.complete, flag(r.passed_4096));
    assert.equal(prior.blocked, integer(r.blocked_4096));
    trials.push(graded(prior, {task:'output', series:'output',checks:integer(r.earned_8192),
      complete:flag(r.passed_8192),blocked:integer(r.blocked_8192),calls:integer(r.calls_8192),prior:prior.id}));
  }
  assert.equal(trials.length, new Set(trials.map(t => t.id)).size);
  assert.equal(anchors.size, 52);
  const pairs = [];
  for (const r of trials) {
    if (r.task !== 'shift' || r.condition !== 'note') continue;
    const history = original.get(key(r.route,r.effort,r.property,'shift','history'));
    if (!history) continue;
    assert.equal(history.input, r.input);
    const outcome = r.complete ? history.complete ? 'both' : 'note_only' : history.complete ? 'history_only' : 'neither';
    pairs.push({model:r.model, hotel:r.hotel, effort:r.effort, input:r.input,
      note_checks:r.checks, history_checks:history.checks, note_finished:r.complete, history_finished:history.complete,
      outcome, standard:r.effort === anchors.get(r.route), route:r.route, property:r.property,
      note_id:r.id, history_id:history.id, source:r.source});
  }
  assert.deepEqual([first.length,trials.length,pairs.length,gaps.length], [2430,2729,580,13]);
  const counts = (input,standard) => {
    const p = pairs.filter(t => t.input === input && t.standard === standard);
    return ['both','note_only','history_only','neither'].map(x => p.filter(t => t.outcome === x).length);
  };
  assert.deepEqual(counts('images',true), [6,1,49,62]);
  assert.deepEqual(counts('transcript',true), [0,0,1,31]);
  // Present standard settings first. Other effort settings remain in the data.
  pairs.sort((x,y) => Number(y.standard) - Number(x.standard));
  return {pairs,trials,gaps};
}

export function serialize(rows) {
  return rows.map(row => JSON.stringify(row) + '\n').join('');
}
if (process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url) {
  const tables = build(await readInputs());
  const dest = process.argv[2];
  if (dest) await mkdir(dest);
  console.log('Verified the Ed25519 signature and the three published score tables.');
  for (const [table,rows] of Object.entries(tables)) {
    const bytes = serialize(rows);
    console.log(table,rows.length,digest(bytes));
    if (dest) await writeFile(resolve(dest,table + '.jsonl'), bytes, {flag:'wx'});
  }
}
