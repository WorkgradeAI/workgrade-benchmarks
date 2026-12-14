// Workgrade by Utlyze. Run with Node.js 22+. See README.md for inputs and output.
import assert from 'node:assert/strict';
import {createHash, verify} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {canonicalJson, rootFingerprint} from '../../results/verify.mjs';

const sha = value => createHash('sha256').update(value).digest('hex');
const read = file => readFileSync(new URL(file, import.meta.url));
const [source, mode] = process.argv.slice(2);
assert(source && (!mode || mode === '--json'), 'Pass a data directory or --download and optionally --json');

async function load(name) {
  if (source !== '--download') return readFileSync(join(source, name));
  const response = await fetch('https://workgrade.org/api/v1/' + name);
  if (!response.ok) throw Error(name + ' returned ' + response.status);
  return Buffer.from(await response.arrayBuffer());
}
const [receipt, report, evidence, expansion] = await Promise.all([
  'field-trials-receipt.json', 'field-trials.json', 'field-evidence.json', 'memory-expansion.json',
].map(load));
const key = read('../../results/public-key.pem');
const {payload, signature_base64} = JSON.parse(receipt);
assert.equal(sha(key), rootFingerprint);
assert.equal(payload.public_key_fingerprint_sha256, rootFingerprint);
assert(verify(null, Buffer.from(canonicalJson(payload)), key, Buffer.from(signature_base64, 'base64')));
assert.equal(sha(report), payload.report_sha256);
assert.equal(sha(evidence), payload.evidence_sha256);
assert.equal(sha(expansion), 'eb7eb415aaf34b30c6d2d9b31d93f59cde86ba939df2f6db3fd5968f5f5ee353');
const later = JSON.parse(expansion);
assert.equal(later.source_field_evidence_sha256, sha(evidence));
assert.equal(later.source_field_report_sha256, sha(report));

const {tasks, corpus} = JSON.parse(evidence);
const job = new Map(tasks.map(row => [row.id, row]));
const kinds = new Map(corpus.rubric);
const pilot = corpus.cases.map(c => ({
  case_id:c.id, customer:c.customer, query:c.query, arena:job.get(c.id).arena, expected_id:c.expectedId,
  notes:corpus.notes.filter(n => n.customer === c.customer).map(n => ({...n, kind:kinds.get(n.id)})),
}));
assert.equal(pilot.length, 24);
assert.equal(later.cases.length, 66);
const extra = read('additional.tsv');
assert.equal(sha(extra), '362058ea8d9d7f9829e9103ea62203c26454692f9a3fc3e356fedd11522554cc');
const table = (data, sep) => data.toString().trimEnd().split('\n').slice(1).map(r => r.split(sep));
const prompts = new Map(table(extra,'\t').map(([id,...items]) => [id, items]));
const category = ['current','previous','related','administrative'];
const roles = ['target','stale','related','routine'];
const text = value => value[0].toUpperCase() + value.slice(1).replaceAll('’', "'");
const compare = (a,b) => a < b ? -1 : a > b ? 1 : 0;
const data = {queries:[], corpus:[], qrels:[], top_ranked:[], current:[], additional:[]};
const answers = new Map(), type = new Map();
const position = [0,0,0,0];
let capitalizationClues = 0;
for (const [i, c] of [...pilot,...later.cases].entries()) {
  const clean = raw => {
    const space = raw.indexOf(' ');
    const head = raw.slice(0,space);
    assert(head === c.customer || head === c.customer + "'s");
    return text(raw.slice(space+1));
  };
  const ref = job.get(c.case_id);
  assert.equal(ref.query, c.query);
  assert.equal(sha(c.customer+'\n'+ref.memory), c.expected_id);
  const lower = c.notes.filter(n => /^[a-z]/.test(n.text.split(/\s+/)[1]));
  if (i >= pilot.length && lower.length === 1 && lower[0].kind === 'target') capitalizationClues++;
  const questions = [clean(c.query), ...prompts.get(c.case_id).map(text)];
  assert.equal(questions.length, 4);
  prompts.delete(c.case_id);
  const notes = roles.map(role => {
    const n = c.notes.find(item => item.kind === role);
    assert.equal(n.id, sha(c.customer+'\n'+n.text));
    assert.equal(n.id === c.expected_id, role === 'target');
    const value = clean(n.text);
    const id = sha('workgrade-note-v1|' + value).slice(0,20);
    data.corpus.push({id, text:value});
    return id;
  });
  const order = id => sha('candidate-order|' + id);
  const candidates = [...notes].sort((a,b) => compare(order(a),order(b)));
  for (const [j, question] of questions.entries()) {
    const q = sha('workgrade-query-v1|' + question).slice(0,20);
    const correct = notes[j];
    position[candidates.indexOf(correct)]++;
    data.queries.push({id:q, text:question});
    data.qrels.push({'query-id':q, 'corpus-id':correct, score:1});
    data.top_ranked.push({'query-id':q, 'corpus-ids':candidates});
    const row = {query_id:q, question, category:category[j], industry:c.arena,
      cohort:i < pilot.length ? 'pilot' : 'expansion', candidates, relevant_id:correct};
    data[j === 0 ? 'current' : 'additional'].push(row);
    answers.set(q, row);
    type.set(correct, category[j]);
  }
}
assert.equal(capitalizationClues, 66);
assert.equal(prompts.size, 0);
assert.equal(answers.size, 360);
assert.equal(type.size, 360);
assert.deepEqual(position,[90,90,90,90]);
const id = row => row.id ?? row['query-id'] ?? row.query_id;
for (const rows of Object.values(data)) rows.sort((a,b) => compare(id(a),id(b)));
if (mode === '--json') {
  console.log(JSON.stringify(data));
} else {
  const raw = read('first-choices.csv');
  assert.equal(sha(raw), '52813ee9439886d673d6bce75915d19e86850262daa6d66e3006181c73706835');
  const picks = new Map(table(raw, ',').map(([q,...selected]) => [q, selected]));
  assert.equal(picks.size, 360);
  const names = raw.toString().split('\n')[0].split(',').slice(1);
  const results = names.map((model,index) => {
    const hits = Object.fromEntries(category.map(item => [item,0]));
    let previousForCurrent = 0;
    for (const [q,row] of answers) {
      const pick = picks.get(q)[index];
      assert(row.candidates.includes(pick));
      if (row.relevant_id === pick) hits[row.category]++;
      if (row.category === 'current' && type.get(pick) === 'previous') previousForCurrent++;
    }
    return {model, hits, total:Object.values(hits).reduce((a,b) => a+b), previousForCurrent};
  });
  console.log(JSON.stringify({capitalizationClues, position, results},null,2));
}
