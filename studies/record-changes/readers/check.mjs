// Check the counts and explanations on the two pages from the rendered datasets.
import {strict as assert} from 'node:assert';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {isDeepStrictEqual as same} from 'node:util';

assert.equal(process.argv.length,3,'Supply the built site folder');
const get=file=>JSON.parse(readFileSync(resolve(process.argv[2],file),'utf8'));
const jobs=get('assets/jobs.json');
const {slots,setups}=get('runs/trials.json');
const {changed,summary}=get('changes/changes.json');
assert.equal(jobs.length,15);
assert.deepEqual(slots,['single','history','reverse','update','exceptions']);
const [large,small,agent,files]=setups;
assert.deepEqual(setups.map(s=>s.key),['inspect27','inspect4','exgentic','nemo']);
function entries(t){
  assert.deepEqual(t.results.map(r=>r.condition),slots);
  return t.results.flatMap(b=>jobs.map(j=>{
    const v=j.versions[b.condition];
    return {job:j.skill,condition:b.condition,exception:v.exception,expected:v.expected,
      reply:b.answers[j.skill],initial:b.edits[j.skill],edited:Object.hasOwn(b.edits,j.skill)};
  }));
}
for(const s of setups){
  assert.deepEqual(s.trials.map(t=>t.trial),[1,2,3]);
  for(const t of s.trials){
    const rows=entries(t);
    assert.equal(rows.length,75);
    assert.equal(rows.filter(r=>same(r.expected,r.reply)).length,t.total);
    assert.equal(new URL(t.source).host,'github.com');
  }
}
const largeRows=large.trials.flatMap(entries);
assert.equal(largeRows.length,225);
assert(largeRows.every(r=>r.reply[0]===r.expected[0] && r.reply[2]===r.expected[2]));
// The dispatch example compares the same five records in both orders, then changes one date.
const dispatch=jobs.find(j=>j.skill==='hom02').versions;
assert.deepEqual(dispatch.reverse.notes,[...dispatch.history.notes].reverse());
assert.deepEqual(dispatch.update.notes,dispatch.history.notes.map(n=>n.code==='T'?{...n,day:61}:n));
assert.deepEqual(dispatch.reverse.notes.map(n=>[n.code,n.value]),[['B',9],['W',12],['T',17],['F',23],['V',19]]);
assert.deepEqual(large.trials.map(t=>t.total),[69,72,70]);
for(const [k,minutes] of Object.entries({single:[72,72,72],history:[112,552,112],reverse:[552,552,552],update:[550,70,70]})){
  const [code,answer,action]=k==='update'?['T',35+18+17,'keep']:['V',35+18+19,'rebook'];
  assert.deepEqual(dispatch[k].expected,[code,answer,action]);
  assert.deepEqual(largeRows.filter(r=>r.job==='hom02'&&r.condition===k).map(r=>r.reply),minutes.map(m=>[code,m,action]));
}
const misses=largeRows.filter(r=>r.reply[1]!==r.expected[1]);
assert.equal(misses.length,14);
assert.equal(misses.filter(r=>r.job==='hom02' && r.reply[1]-r.expected[1]===480).length,5);
assert.equal(misses.filter(r=>r.job==='hom02' && r.reply[1]-r.expected[1]===40).length,5);
assert.equal(misses.filter(r=>r.job==='law06' && r.expected[1]===102 && r.reply[1]===112).length,4);
for(const t of small.trials){
  assert.deepEqual(t.results,small.trials[0].results);
  const answered=entries(t).filter(r=>r.reply);
  assert.equal(answered.length,74);
  assert(answered.every(r=>/^[a-z]$/.test(r.reply[0])));
  assert.equal(answered.filter(r=>same([r.reply[0].toUpperCase(),...r.reply.slice(1)],r.expected)).length,1);
  assert.equal(answered.filter(r=>!same(r.reply.slice(1),r.expected.slice(1))).length,72);
  assert.equal(answered.filter(r=>r.reply[2]===r.expected[2]).length,28);
}
const [a,b,c]=agent.trials.map(entries);
assert.deepEqual(a,c);
const diff=a.map((r,i)=>[r,b[i]]).filter(([x,y])=>!same(x.reply,y.reply));
assert.equal(diff.length,5);
assert(diff.every(([x,y])=>x.exception==='withdrawn' && !same(x.reply,x.expected) && same(y.reply,y.expected)));
const edits=files.trials.map(t=>entries(t).filter(r=>r.edited));
assert.deepEqual(edits.map(rs=>rs.length),[0,3,1]);
assert(edits[1].every(r=>same(r.initial,r.expected)&&!same(r.reply,r.expected)));
assert(edits[2].every(r=>!same(r.initial,r.expected)&&same(r.reply,r.expected)));
const invoice=edits[1].find(r=>r.job==='fin01' && r.condition==='update');
assert.deepEqual(invoice.initial,['W',800,'call']);
assert.deepEqual(invoice.reply,['none',null,'ask']);

assert.equal(new Set(changed.map(p=>p.key)).size,23);
const dispatchStudy=changed.find(p=>p.key==='deepseek-v4.1-flash-1017-iq2-xxs~hom02');
assert.equal(dispatchStudy.effort,'thinking off');
assert.deepEqual(dispatchStudy.decisions.map(d=>d.value),[['V',72,'keep'],['V',72,'keep'],['V',72,'keep'],['V',72,'rebook']]);
assert.equal(new Set(dispatchStudy.decisions.slice(0,3).map(d=>d.prompt_sha256)).size,1);
assert.deepEqual(summary.comparisons.map(s=>s.changed),[4,5,5,23,21,20]);
assert.deepEqual(summary.correct,[396,398,397,395]);
assert.deepEqual([summary.pairs,summary.bothRight,summary.bothWrong],[435,384,28]);
assert.deepEqual(Object.values(summary.checks).map(c=>c.changed),[23,23,20,18]);
assert.equal(changed.filter(p=>p.consistentAnswer).length,18);
assert.equal(changed.filter(p=>p.direction==='lost').length,12);
assert.equal(changed.filter(p=>p.decisions[0].value[2]!==p.decisions[3].value[2]).length,10);
for(const p of changed){
  const job=jobs.find(j=>j.skill===p.skill);
  const key=job.versions.history.expected;
  const [first,second,third,reverse]=p.decisions;
  assert.deepEqual(job.versions.reverse.expected,key);
  assert.deepEqual(job.versions.reverse.notes,job.versions.history.notes.toReversed());
  assert.notEqual(first.passed,reverse.passed);
  assert.equal(first.passed,p.direction==='lost');
  assert.equal(same(first.value,second.value)&&same(first.value,third.value),p.consistentAnswer);
  assert.equal(p.consistentAnswer,p.consistentGrade);
  for(const r of p.decisions){
    assert.equal(same(r.value,key),r.passed);
    const u=new URL(r.link);
    assert.equal(u.origin,'https://workgrade.org');
    assert.equal(u.searchParams.get('model'),p.model);
  }
}
console.log('Verified 900 grades, twelve score totals, timing offsets, all four edits and all 92 source replies for the 23 changes.');
