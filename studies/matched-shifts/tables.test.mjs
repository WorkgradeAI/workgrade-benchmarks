import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {authenticate,build,readInputs,inputs,serialize} from './tables.mjs';

const source=await readInputs();
const {pairs,trials,gaps}=build(source);
const byId=new Map(trials.map(t=>[t.id,t]));
const groups=(list,fn)=>Object.fromEntries([...new Set(list.map(fn))].sort().map(v=>[v,list.filter(t=>fn(t)===v).length]));
test('integrity check rejects changed data, key, or signed metadata',()=>{
  for(const n of [...inputs,'../../results/public-key.pem']){
    assert.throws(()=>authenticate({...source,[n]:source[n]+' '}));
  }
  const name='factor-receipt.json',entry=JSON.parse(source[name]);
  entry.payload.files[inputs[1]]='0'.repeat(64);
  assert.throws(()=>authenticate({...source,[name]:JSON.stringify(entry)}),/signature/);
});
test('signed results and missing attempts are disjoint',()=>{
  assert.equal(byId.size,2729);
  assert.deepEqual(groups(trials,r=>r.series),{primary:2105,changes:312,repeat:240,output:72});
  assert.deepEqual(groups(trials,r=>r.task),{shift:1171,checkpoint:1246,output:72,repeat:240});
  assert.equal(trials.filter(r=>r.task==='repeat'&&r.same_adapter).length,162);
  assert.equal(gaps.length,13);
  for(const g of gaps){
    assert(!('checks' in g || 'complete' in g));
    assert(!byId.has([g.route,g.effort,g.property,g.task,g.condition].join('|')));
  }
  assert.equal(trials.filter(r=>r.series==='primary'||r.series==='changes').reduce((x,r)=>x+r.labels.length,0),3196);
});
test('each follow-up points to the original trial under the same condition',()=>{
  for(const t of trials){
    const link=new URL(t.source);
    assert.equal(link.origin,'https://workgrade.org');
    assert.equal(link.pathname,'/factors/');
    assert.equal(link.searchParams.get('model'),t.route);
    assert.equal(link.searchParams.get('seed'),String(t.property));
    if(t.prior===null){
      assert(['shift','checkpoint'].includes(t.task));assert.equal(link.hash,'#property');
    }else{
      const first=byId.get(t.prior);
      assert(first && !first.prior);
      for(const k of ['route','hotel','input','condition','effort','possible'])assert.equal(t[k],first[k]);
      assert.equal(link.searchParams.get('run'),t.condition);
      assert.equal(link.hash,t.task==='repeat'?'#repeat-handoffs':'#output-limits');
    }
  }
});
test('the same two full shifts never enter the paired table twice',()=>{
  const used=new Set();
  for(const p of pairs){
    const a=byId.get(p.note_id),b=byId.get(p.history_id);
    assert.equal(a.task,'shift');assert.equal(a.condition,'note');
    assert.equal(b.task,'shift');assert.equal(b.condition,'history');
    for(const row of [a,b]){
      assert(!used.has(row.id));used.add(row.id);
      for(const k of ['effort','input','route','property','hotel'])assert.equal(row[k],p[k]);
    }
    assert.equal(a.source,b.source);
    assert.deepEqual([p.note_checks,p.history_checks],[a.checks,b.checks]);
  }
  assert.equal(used.size,1160);
  const normal=pairs.filter(t=>t.standard);
  assert.deepEqual(groups(normal,r=>r.input),{images:118,transcript:32});
  assert.deepEqual(groups(normal.filter(t=>t.input==='images'),r=>r.outcome),{both:6,history_only:49,note_only:1,neither:62});
  assert.equal(normal.find(t=>t.outcome==='note_only').route,'gemini-pro-orchestrator');
});
test('verify the hotel example and the three score tables',()=>{
  for(const [route,left,right] of [['gpt-6.2-astra',20,20],['gpt-6.3-astra',17,20]]){
    const p=pairs.find(t=>t.route===route&&t.hotel===3&&t.effort==='high'&&t.standard);
    assert.equal(p.input,'images');assert.deepEqual([p.note_checks,p.history_checks],[left,right]);
  }
  const digests=[pairs,trials,gaps].map(rows=>createHash('sha256').update(serialize(rows)).digest('hex'));
  assert.deepEqual(digests,[
    '4dc998e60102de5d751bc0d377b18b405d15d97a104bbd878a6c857d54c9e4c0',
    'ecffab39a03efab9ba6d78173a20b59a7101dbed9b3739173fee233600a49c3b',
    'ef645e1b68b324a0a4faef1dbcccaf87f07380fc29efa12ac8d2f609e72c784a'
  ]);
});
