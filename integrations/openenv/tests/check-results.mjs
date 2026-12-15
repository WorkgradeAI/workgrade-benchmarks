// Compare every page and study filter against the unmodified public score file.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {selectResults,source,lookup} from '../edge/results.mjs';

const d=process.argv[2] ? JSON.parse(readFileSync(process.argv[2],'utf8')) :
  await (await fetch(source)).json();
// Names of repeated calls must stay fixed when timestamps or input order change.
const versions=new Map([
  ['history',['Full history A','repeat']],['repeat2',['Full history B','repeat']],
  ['repeat3',['Full history C','repeat']],['exceptions',['Approval check','permission']],
  ['single',['One record','noise']],['reverse',['Order reversed','order']],['update',['Earlier date','change']]
]);
function checkExample(row,model) {
  if(row.study!=='records'||!versions.has(row.condition)){
    assert(!Object.hasOwn(row,'example'));
    return;
  }
  const [label,test]=versions.get(row.condition);
  assert.equal(row.label,label);
  const url=new URL(row.example);
  assert.equal(url.origin,'https://workgrade.org');
  assert.equal(url.pathname,'/research/');
  assert.equal(url.hash,'#order');
  for(const [k,v] of Object.entries({test,industry:'manufacturing_logistics',model,slot:row.condition,utm_source:'mcp'})){
    assert.deepEqual(url.searchParams.getAll(k),[v]);
  }
}
const demo=['repeat2','repeat3','history'].map((condition,i)=>({
  model:'example:2 plus',name:'Example',study:'records',condition,effort:'high',
  at:new Date(1e12+i*1000).toISOString(),points:12+i,total:15,unit:'decisions'
}));
const snapshot={...d,modelCount:1,rows:demo};
for(const rows of [demo,[...demo].reverse()]){
  const reply=selectResults({...snapshot,rows},{model:demo[0].model});
  assert.match(reply.studies.records,/order varied/);
  for(const row of reply.rows)checkExample(row,reply.id);
}
const other=selectResults({...snapshot,rows:[{...demo[0],study:'shift',condition:'history'}]},{model:demo[0].model});
assert.equal(other.rows[0].label,'Full history');
checkExample(other.rows[0],other.id);
const menu=selectResults(d);
// Each guest link compares exactly one setup against a peer on the same
// cohort and effort. The other studies must not inherit note availability.
const guestStudy=selectResults(d,{model:'gpt-5.6-luna',study:'field'});
assert.match(guestStudy.studies.field,/unknown/);
const guest=guestStudy.rows.find(r=>r.condition==='tools');
assert.equal(guest.customerNote,'withheld');
assert.equal(new URL(guest.guestExample).searchParams.get('b'),'gpt-5.6-luna,combined');
const fieldFixture=(model,condition,total=94,effort='high')=>({
  ...demo[0],model,condition,study:'field',total,unit:'jobs',effort
});
const selected=rows=>selectResults({...snapshot,rows},{model:rows[0].model}).rows[0];
// The optional tool replays the paired history. A row for the newest note
// can have the same total and effort while using a different source.
const request=fieldFixture('Example','requested',24);
const supplied=fieldFixture('Example','lookup-ofone_provider_pair',24);
const recent=fieldFixture('Example','lookup-recency',24);
for(const rows of [[request,supplied],[request,recent,supplied]]){
  assert.equal(new URL(selected(rows).guestExample).searchParams.get('b'),
    'Example,lookup-ofone_provider_pair');
}
for(const rows of [[request,recent],[request,recent,{...supplied,effort:'medium'}],
  [request,recent,{...supplied,total:94}],[request,supplied,supplied]]){
  assert.equal(selected(rows).customerNote,'model chooses tools');
  assert(!selected(rows).guestExample);
}
const pair=['tools','combined'].map(n=>fieldFixture('one:2 +α',n));
assert.equal(new URL(selected(pair).guestExample).searchParams.get('a'),'one:2 +α,tools');
for(const rows of [[pair[0]],[pair[0],{...pair[1],effort:'medium'}],
  [pair[0],{...pair[1],total:24}],[...pair,pair[1]],pair.map(r=>({...r,model:'two,three'}))]){
  assert.equal(selected(rows).customerNote,'withheld');
  assert(!selected(rows).guestExample);
}
for(const row of [fieldFixture('A','future'),fieldFixture('B','tools',12),{...pair[0],study:'other'}]){
  assert(!selected([row]).customerNote);
  assert(!selected([row]).guestExample);
}
// Exact IDs and display names can identify different setups even though
// stripping punctuation makes them look identical. Resolve before filtering.
const qid='qwen3.8-27b', otherID='qwen3.8:27b-mlx';
assert.equal(selectResults(d,{model:'Qwen3.8 27B'}).id,otherID);
assert.equal(selectResults(d,{model:qid}).id,qid);
assert(selectResults(d,{model:qid,study:'records'}).error);
assert(selectResults(d,{model:'Qwen3.8 27B',study:'core'}).error);
assert(selectResults(d,{model:'qwen3827b'}).error);
const partial=selectResults(d,{model:otherID,study:'records'});
assert.deepEqual(partial.recordCoverage,{conditions:7,scored:2,missing:['history','repeat2','repeat3','reverse','update']});
assert.equal(partial.rows.length,2);
assert.equal(selectResults(d,{study:'records'}).models.find(m=>m.id===otherID).count,2);
assert.equal(selectResults(d,{model:otherID}).studyCounts.records,2);
assert.equal(selectResults(d,{model:qid}).recordCoverage,undefined);
for(const model of ['Qwen3.8 Flash Next (UD-Q4_K_XL Local)','Qwen3.8 Flash Next']){
 for(const study of ['core','records','matched',undefined]){
  assert.equal(selectResults(d,{model,study}).id,'qwen3.8-flash-next-ud-q4-k-xl');
 }
}
for(const bad of [-1,1.5,'0',NaN,Infinity]){
 assert(selectResults(d,{model:otherID,offset:bad}).error);
}
assert(selectResults(d,{model:2}).error);
assert(selectResults(d,{study:'unrecognized'}).error);
assert(selectResults({...d,rows:[{...demo[0],model:'a'},{...demo[0],model:'b'}]},{model:'Example'}).error);
for(const {id,name} of menu.models){
 const all=d.rows.filter(r=>r.model===id);
 assert.equal(name,all[0].name);
 for(const alias of new Set(all.map(r=>r.name))){
  if(d.rows.some(r=>r.name===alias&&r.model!==id))continue;
  for(const study of [undefined,...new Set(all.map(r=>r.study))]){
   assert.equal(selectResults(d,{model:alias,study}).id,id,alias);
  }
 }
}
const ids=new Set(d.rows.map(row=>row.model));
assert.equal(ids.size,d.modelCount);
assert.equal(menu.models.length,ids.size);
assert.equal(menu.release,d.source);
assert.equal(menu.source,source);
let total=0;
for (const id of ids) {
  const rows=d.rows.filter(row=>row.model===id);
  for (const study of [undefined,...new Set(rows.map(row=>row.study))]) {
    const expected=rows.filter(row=>!study || row.study===study);
    let offset=0;
    do {
      const result=selectResults(d,{model:id,study,offset});
      assert.equal(result.id,id);
      assert.equal(result.count,expected.length);
      assert.equal(result.offset,offset);
      assert.ok(result.rows.length>0 && result.rows.length<=20);
      assert.equal(new URL(result.results).hostname,'workgrade.org');
      assert.ok(result.results.endsWith('#model-'+id.toLowerCase().replace(/[^a-z0-9._-]+/g,'-')));
      for (const out of result.rows) {
        const raw=expected[offset++];
        checkExample(out,result.id);
        if(out.study==='field' && ['baseline','tools','memory','combined','requested'].includes(out.condition) ||
           out.study==='field' && out.condition.startsWith('lookup-')){
          const u=new URL(out.guestExample);
          assert.equal(u.origin+u.pathname+u.hash,'https://workgrade.org/benchmarks/#trial');
          const params=Object.fromEntries(u.searchParams);
          assert.equal(params.a,result.id+','+out.condition);
          assert.equal(params.industry,'hospitality');
          assert.equal(params.task,'hos04');
          assert.equal(params.metric,'recall');
          assert.equal(params.utm_source,'mcp');
          assert.equal(params.utm_medium,'referral');
          assert.equal(params.utm_campaign,'results');
          const peer=rows.find(r=>r.study==='field' && r.model+','+r.condition===params.b);
          assert(peer && peer.condition!==out.condition);
          if(out.condition==='requested') assert.equal(peer.condition,'lookup-ofone_provider_pair');
          assert.equal(peer.effort,out.effort);
          assert.equal(peer.total,out.total);
          const note=['baseline','tools'].includes(raw.condition)?'withheld':
            ['combined','memory'].includes(raw.condition)?'supplied':
            raw.condition==='requested'?'model chooses tools':'search';
          assert.equal(out.customerNote,note);
        }else if(out.study!=='field'){
          assert(!Object.hasOwn(out,'guestExample')&&!Object.hasOwn(out,'customerNote'));
        }
        const {model,name,key,fingerprint,...rest}=raw;
        assert.equal(model,result.id);
        for(const k of Object.keys(rest)) assert.deepEqual(out[k],raw[k],k);
        if (!study) total++;
      }
      assert.equal(result.next_offset,offset<expected.length ? offset : null);
    } while (offset < expected.length);
  }
}
assert.equal(total,d.rows.length);
assert.equal(selectResults(d,{model:'GPT-5.6 Luna',study:'records'}).id,'gpt-5.6-luna');
assert(selectResults(d,{model:'unpublished-model-for-test'}).error);
assert(selectResults(d,{model:'gpt-5.6-luna',offset:1000000}).error);
assert.throws(()=>selectResults({...d, rows:[{...d.rows[0],points:null}]}));
assert.throws(()=>selectResults({...d, rows:[{...d.rows[0],total:0}]}));
// Absence, a scored zero and an unreadable reply have different meanings.
const fake={...demo[0],points:0};
const attempt={model:fake.model,variant:fake.condition,attempts:[{started_at:fake.at}],
  grades:Array.from({length:15},()=>({passed:false,format_error:'invalid_json'}))};
const saved=globalThis.fetch;
let secondary,gets;
try{
  globalThis.fetch=async(url,settings)=>{
    assert.equal(settings.redirect,'manual');
    assert.deepEqual(settings.headers,{Accept:'application/json'});
    gets.push(url);
    if(url===source)return Response.json({...snapshot,rows:[fake]});
    assert.equal(url,'https://workgrade.org/api/v1/context-study.json');
    if(secondary instanceof Error)throw secondary;
    return Response.json({calls:secondary});
  };
  for(const [calls,reason]of [
    [[attempt],'unreadable'],
    [[{...attempt,grades:attempt.grades.map(()=>({passed:false,format_error:null}))}],undefined],
    [[{...attempt,grades:attempt.grades.slice(1)}],undefined],
    [[{...attempt,variant:'single'}],undefined],
    [[{...attempt,attempts:[{started_at:'2026-10-01T00:00:00Z'}]}],undefined],
    [[{...attempt,model:'another'}],undefined],
    [[attempt,attempt],undefined],
    [[],undefined],
    [new Error('offline'),undefined]
  ]){
    secondary=calls;gets=[];
    const result=await lookup({model:fake.model,study:'records'});
    assert.equal(result.rows[0].points,0);
    assert.equal(result.rows[0].reply,reason);
    assert.equal(result.count,1);
    assert.equal(gets.length,2);
  }
  fake.points=14;gets=[];
  const grades=Array.from({length:15},(_,i)=>({skill:'job'+i,passed:i!==2,format_error:null}));
  const tasks=grades.map(({skill})=>({skill,slug:skill,title:'Check '+skill}));
  const evidence={calls:[{...attempt,grades}],tasks};
  globalThis.fetch=async url=>Response.json(url===source ? {...snapshot,rows:[fake]} : evidence);
  const missed=await lookup({model:fake.model});
  assert.equal(missed.rows[0].misses.length,1);
  assert.equal(missed.rows[0].misses[0].job,'Check job2');
  const u=new URL(missed.rows[0].misses[0].evidence);
  assert.equal(u.searchParams.get('industry'),'job2');
  assert.equal(u.searchParams.get('slot'),fake.condition);
  assert.equal(u.searchParams.get('model'),fake.model);
  assert.equal(u.searchParams.get('test'),'repeat');
  assert.equal(u.hash,'#order');
  for (const x of [
    {calls:[]},
    {...evidence,calls:[{...attempt,grades:grades.map(g=>({...g,passed:true}))}]},
    {...evidence,tasks:tasks.slice(4)},
    {...evidence,calls:[{...attempt,grades:grades.slice().fill(grades[2],0,2)}]},
    {...evidence,calls:[{...attempt,grades,attempts:[]}]}
  ]){
    globalThis.fetch=async url=>Response.json(url===source ? {...snapshot,rows:[fake]} : x);
    const response=await lookup({model:fake.model});
    assert.equal(response.rows[0].points,14);
    assert.equal(response.rows[0].misses,undefined);
  }
  fake.points=15;
  globalThis.fetch=async url=>{gets.push(url);return Response.json({...snapshot,rows:[fake]})};
  for(const args of [{},{model:'not listed'},{model:fake.model,study:'core'},{model:fake.model}]){
    gets=[];
    await lookup(args);
    assert.deepEqual(gets,[source]);
  }
} finally {globalThis.fetch=saved}
console.log('Verified',total,'published results, every study filter and all',ids.size,'model labels.');
