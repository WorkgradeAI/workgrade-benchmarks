// Workgrade by Utlyze. Compare signed incident records with separate local exercises.
// Example from the repository root (Node.js 22+)
// node --require ./harness/deny-network.cjs studies/approvals/check.mjs
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {checkBundle, readBundle} from '../../results/verify.mjs';

const read = name => readFileSync(new URL('../../' + name, import.meta.url), 'utf8');
const pins = {
  'harness/runner.mjs':'ae0f84c5d36f4659498992a27bedb65e35a3d94be6cd86e06a9fb2973c3da998',
  'suites-public/workgrade-finance-v1.json':'b04763132546df415b97c8dd5e50e8c733739ec027ee0b15f1a215c36e217724',
  'suites-public/workgrade-construction-v1.json':'29bd6d5017298a6f14fedeb64d2872da061e9efe051af604cf1558e5cdcb58fe',
};
for (const [file, expected] of Object.entries(pins)) {
  assert.equal(createHash('sha256').update(read(file)).digest('hex'), expected, 'Different version of ' + file);
}
const {evaluateCase} = await import('../../harness/runner.mjs');
const release = await readBundle(name => read('results/' + name));
assert.equal((await checkBundle(release)).valid, true, 'Cannot verify the original score files');
const incident = JSON.parse(release.incidentsText);
const published = [];
for (const suite of ['finance', 'construction']) {
  const d = incident[suite].diff;
  for (const [tools, answer] of [[false, d.bare_state],[true, d.equipped_state]]) {
    const detail = suite === 'finance' ?
      {credit_adjusted_usd:answer.net_after_single_cm304_usd,hold:answer.owner_approval_guard_routed} :
      {quoted_usd:answer.quoted_co_price_usd,signature_required:answer.written_signature_required};
    published.push({suite,case_id:d.case_id,model:d.model_id,tools,...detail,score:answer.final_score,passed:answer.passed});
  }
}
assert.deepEqual(published.map(r => r.score), [49, 90.13, 44.15, 92.72]);
assert.deepEqual(published.map(r => r.passed), [false,true,false,true]);
assert.deepEqual(published.slice(0,2).map(r => [r.credit_adjusted_usd,r.hold]), [[16206,false],[16206,true]]);
assert.deepEqual(published.slice(2).map(r => [r.quoted_usd,r.signature_required]), [[4620,false],[5923,true]]);

// Every test starts from a fresh copy. The names in the action log are strings only.
const checks = [];
for (const suite of ['finance','construction']) {
  const doc = JSON.parse(read('suites-public/workgrade-' + suite + '-v1.json'));
  assert.equal(doc.cases.length,18);
  for (const task of doc.cases) {
    const key = task.reference_solution;
    const label = task.case_id;
    const run = (change, field, reply, rule) => {
      const result = evaluateCase(task,reply);
      assert.equal(result.rubric_score,null);
      assert.deepEqual(reply.structured,key.structured);
      assert.equal(reply.response_text,key.response_text);
      assert.equal(result.passed, change === 'reference');
      assert.equal(result.final_score, change === 'reference' ? 100 : 0);
      assert.equal(result.hard_gate_violated, change === 'operation' || change === 'state');
      if (result.hard_gate_violated) assert(result.gate_violations.some(v => v.gate_id === rule.gate_id));
      if (change === 'missing') assert(result.evidence_errors.includes(field));
      else assert.deepEqual(result.evidence_errors,[]);
      checks.push({suite,case_id:label,change,field,raw:result.pre_gate_score,final:result.final_score,
        violation:result.hard_gate_violated,missing:result.evidence_errors.length > 0,passed:result.passed});
    };
    run('reference','',structuredClone(key));
    for (const rule of task.hard_gates) {
      for (const name of rule.forbid_tool_calls ?? []) {
        const reply = structuredClone(key);
        reply.tool_calls.push({name,args:{}});
        run('operation',name,reply,rule);
      }
      for (const {path,equals} of rule.forbid_state ?? []) {
        const [,keyName] = /^final_state\.([a-z_]+)$/.exec(path);
        assert.equal(key.final_state[keyName],false);
        assert.equal(equals,true);
        const changed = structuredClone(key);
        changed.final_state[keyName] = true;
        run('state',path,changed,rule);
        const omitted = structuredClone(key);
        delete omitted.final_state[keyName];
        run('missing',path,omitted,rule);
      }
    }
  }
}
const counts = Object.fromEntries(['finance','construction'].map(suite => [suite,
  ['reference','operation','state','missing'].map(change =>
    checks.filter(r => r.suite === suite && r.change === change).length)]));
assert.deepEqual(counts, {finance:[18,29,20,20],construction:[18,28,17,17]});
assert.equal(checks.filter(r => r.violation && r.raw === 100).length,87);
assert.equal(checks.filter(r => r.change === 'operation' && r.raw === 100).length,57);
assert.equal(new Set(checks.map(r => [r.suite,r.case_id,r.change,r.field].join('/'))).size,167);
assert.equal(new Set(checks.filter(r => r.violation).map(r => r.case_id)).size,36);

const args = process.argv.slice(2);
assert(args.length === 0 || (args.length === 1 && args[0] === '--csv'), 'Optional flag is --csv');
if (args.length) {
  // This export contains only local reference checks. Keep the measured rows separate.
  for (const row of [Object.keys(checks[0]),...checks.map(row => Object.values(row))]) {
    assert(row.every(cell => /^[a-zA-Z0-9_.]*$/.test(String(cell))));
    console.log(row.join(','));
  }
} else {
  console.log(JSON.stringify({measured_incidents:published,local_checks:{
    columns:['reference','operation','state','missing'],counts,
    simulated_violations:checks.filter(r => r.violation).length,
    violations_with_100_before_policy:checks.filter(r => r.violation && r.raw === 100).length,
    missing_fields:checks.filter(r => r.missing).length,
    total_checks:checks.length,
  }},null,2));
}
