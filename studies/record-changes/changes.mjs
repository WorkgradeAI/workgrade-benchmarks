// Join the four returned orderings by model setup and work order.
// The imported checker verifies Ed25519, prompt bytes, reply bytes and all grades.
import './check.mjs';
import { strict as assert } from 'node:assert';
import { isDeepStrictEqual as same } from 'node:util';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { join } from 'node:path';

const read = async name => JSON.parse(await readFile(new URL(name, import.meta.url), 'utf8'));
const { tasks, models, calls } = await read('./context-study.json');
const { payload } = await read('./research-receipt.json');
const slots = ['history', 'repeat2', 'repeat3', 'reverse'];
const labels = ['Original A', 'Original B', 'Original C', 'Reversed'];
const fields = ['record', 'amount', 'action'];
const jobs = Object.fromEntries(tasks.map(task => {
  assert.deepEqual(task.versions.history.notes.toReversed(), task.versions.reverse.notes);
  assert.deepEqual(task.versions.history.expected, task.versions.reverse.expected);
  const { skill, slug, title, subject, account, due, industry, brief, unit } = task;
  const { notes, expected } = task.versions.history;
  const eligible = notes.filter(n => n.account === account && n.day <= due && n.status === 'approved');
  const latest = eligible.toSorted((a,b) => b.day - a.day)[0];
  assert.equal(latest.code, expected[0]);
  return [skill, { skill, slug, title, subject, account, due, industry, brief, unit, notes, expected }];
}));

const pairs = [], missing = [];
for (const {id, name, route} of models) {
  const trials = slots.map(v => calls.find(c => c.model === id && c.variant === v));
  assert(trials.every(Boolean));
  if (trials.some(c => !c.grades)) {
    missing.push({ id, absent: trials.filter(c => !c.grades).map(c => c.variant) });
    continue;
  }
  const { effort } = trials[0];
  assert(trials.every(c => c.effort === effort));
  assert(trials.slice(0, 3).every(c => c.prompt_sha256 === trials[0].prompt_sha256));
  assert.notEqual(trials[0].prompt_sha256, trials[3].prompt_sha256);
  for (const {skill, expected, slug} of Object.values(jobs)) {
    const decisions = trials.map(c => {
      const g = c.grades.find(x => x.skill === skill);
      const errors = g.format_error ? ['format'] : fields.filter((_, i) => g.value[i] !== expected[i]);
      assert.equal(!errors.length, g.passed);
      const url = new URL('https://workgrade.org/research/');
      url.search = new URLSearchParams({
        test: c.variant.startsWith('repeat') ? 'repeat' : 'order',
        industry:slug, model:id, slot:c.variant, utm_source:'workgrade_audit',
        utm_medium:'referral', utm_campaign:'record_order',
      });
      url.hash = 'order';
      // This is a sensitivity check for one ambiguous sentence. It never alters a grade.
      const alternative = skill === 'law06' && same(g.value, ['W',112,'oversize']);
      return { value:g.value, passed:g.passed, errors, alternative, link:url.href,
        reply_sha256:c.answer_sha256, prompt_sha256:c.prompt_sha256 };
    });
    const [a,b,c,r] = decisions;
    const consistentGrade = a.passed === b.passed && a.passed === c.passed;
    const consistentAnswer = same(a.value,b.value) && same(a.value,c.value);
    const valid = decisions.every(d => !d.errors.includes('format'));
    const direction = a.passed === r.passed ? 'same' : a.passed ? 'lost' : 'gained';
    const errors = direction === 'same' ? [] : (a.passed ? r : a).errors;
    pairs.push({ key: id+'~'+skill, model:id, name, route, effort, skill, direction,
      consistentGrade, consistentAnswer, valid, errors, decisions });
  }
}
assert.equal(missing.length,1);
assert.equal(pairs.length,435);
assert.equal(new Set(pairs.map(p => p.key)).size,pairs.length);
const count = (rows, predicate) => rows.filter(predicate).length;
const changed = pairs.filter(p => p.direction !== 'same');
const stable = changed.filter(p => p.consistentGrade);
const byError = Object.fromEntries(fields.map(f => [f, count(changed,p => p.errors.includes(f))]));
const pattern = Object.create(null);
for (const row of changed) {
  const key = row.errors.join('+');
  pattern[key] = (pattern[key] ?? 0) + 1;
  assert(row.valid);
  assert.equal(row.consistentAnswer,row.consistentGrade);
}
const sensitivity = (group, allow) => {
  const passed = d => d.passed || (allow && d.alternative);
  const lost = count(group,p => passed(p.decisions[0]) && !passed(p.decisions[3]));
  const gained = count(group,p => !passed(p.decisions[0]) && passed(p.decisions[3]));
  return {pairs:group.length, lost, gained, changed:lost+gained};
};
const checks = {
  signed: sensitivity(pairs,false), excludeInvalid: sensitivity(pairs.filter(p => p.valid),false),
  acceptEither: sensitivity(pairs,true), omitPacket: sensitivity(pairs.filter(p => p.skill !== 'law06'),false),
};
const comparisons = [[0,1],[0,2],[1,2],[0,3],[1,3],[2,3]].map(([i,j]) => {
  const lost = count(pairs,p => p.decisions[i].passed && !p.decisions[j].passed);
  const gained = count(pairs,p => !p.decisions[i].passed && p.decisions[j].passed);
  return { from:labels[i], to:labels[j], changed:lost+gained, lost, gained };
});
const summary = {
  source:payload.study_sha256,
  pairs:pairs.length, setups:new Set(pairs.map(p => p.model)).size,
  changedSetups:new Set(changed.map(p => p.model)).size,
  correct:slots.map((_,i) => count(pairs,p => p.decisions[i].passed)),
  variedOriginals:count(pairs,p => !p.consistentGrade),
  stableOriginals:stable.length,
  stableLost:count(stable,p => p.direction === 'lost'),
  stableGained:count(stable,p => p.direction === 'gained'),
  bothRight:count(pairs,p => p.decisions[0].passed && p.decisions[3].passed),
  bothWrong:count(pairs,p => !p.decisions[0].passed && !p.decisions[3].passed),
  differentActions:count(changed,p => p.decisions[0].value[2] !== p.decisions[3].value[2]),
  byError, pattern, checks, comparisons, missing,
};
assert.deepEqual(summary.correct,[396,398,397,395]);
assert.deepEqual(comparisons.map(c => c.changed),[4,5,5,23,21,20]);
assert.deepEqual([summary.bothRight,summary.bothWrong,summary.variedOriginals],[384,28,7]);
assert.deepEqual([summary.changedSetups,summary.stableOriginals,summary.stableLost,summary.stableGained],[8,18,11,7]);
assert.deepEqual(byError,{record:11,amount:21,action:10});
assert.equal(summary.differentActions,10);
assert.deepEqual(checks.signed,{pairs:435,lost:12,gained:11,changed:23});
assert.deepEqual(checks.excludeInvalid,{pairs:420,lost:12,gained:11,changed:23});
assert.equal(checks.acceptEither.changed,20);
assert.equal(checks.omitPacket.changed,18);
console.log(JSON.stringify(summary,null,2));

function table(rows) {
  const headings = ['Model setup','Effort','Order ID','Job','Direction vs original A','Same pass or fail on A, B, C',
    'Same answer on A, B, C','Scoreable format on all four','Missed fields on the failing side of a change',
    'Required record','Required amount','Required action','Unit',
    ...labels.flatMap(label => ['record','amount','action','result','alternate reading','source link','reply SHA-256'].map(k => label+' '+k))];
  const data = rows.map(p => {
    const job = jobs[p.skill];
    return [p.model,p.effort ?? 'unspecified',p.skill,job.title,p.direction,p.consistentGrade,
      p.consistentAnswer,p.valid,p.errors.join(' + '),...job.expected,job.unit,
      ...p.decisions.flatMap(d => [...(d.value ?? ['', '', '']), d.errors[0]==='format' ? 'invalid' : d.passed ? 'pass' : 'fail',
                                    d.alternative,d.link,d.reply_sha256])];
  });
  const csv = value => {
    const cell = String(value ?? '');
    assert(!/^[\s]*[=+\-@]/.test(cell));
    return '"'+cell.replaceAll('"','""')+'"';
  };
  return [headings,...data].map(r => {
    assert.equal(r.length,headings.length);
    return r.map(csv).join(',');
  }).join('\n')+'\n';
}
if (process.argv.length === 3) {
  const dir = process.argv[2];
  await mkdir(dir,{recursive:true});
  const save = (name, body) => writeFile(join(dir,name),body);
  await save('changed-decisions.csv',table(changed));
  await save('all-pairs.csv',table(pairs));
  await save('changes.json',JSON.stringify({summary,slots,jobs,changed})+'\n');
}
