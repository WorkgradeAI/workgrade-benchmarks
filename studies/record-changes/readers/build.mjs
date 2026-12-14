// Build two static readers from signed study data and released final responses.
import { strict as assert } from 'node:assert';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdirSync, copyFileSync, readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { metadata } from './metadata.mjs';
import { describe } from './jobs.mjs';
import { score } from '../../../integrations/openenv/server/scoring.mjs';

const here = fileURLToPath(new URL('.',import.meta.url));
const root = resolve(here,'../../..');
assert.equal(process.argv.length,4,'Supply the destination and extracted Workgrade Inspect 1.0.0 repository');
const out = resolve(process.argv[2]);
const inspect = resolve(process.argv[3]);
const read = path => readFileSync(path,'utf8');
const sha = s => createHash('sha256').update(s).digest('hex');
const pinned = (path,hash) => {
  const s=read(path);
  assert.equal(sha(s),hash);
  return s;
};
const inspectHashes = [
 '6728c8e7a60c608f17ddb2b7397888c7b6821d2aa011c3e4eedd5c9c42c60279',
 'a5a73a7285afe085555d4740f0200b23320fb1afbe774cbf1cbe8da824e0a6cc',
 'a7ebabac57212b163ddd2ddb5a862dde7079d2d1fee31b219a68204993ac8421',
 '48819cbccda1878349ebaaffae989a879b5b0b6a3b2cd84f5accbda11e3e5c21',
 '92d3a7f59aa99f21f0e3345104d106fe23728066eff8b58b22d8dcdcb15fdb72',
 '49975da9bd19be3ebbdb22e411586c06256ff256839a8139a425b0fd8aa73385',
];
const exHashes = ['43067f44d795c0571ae15f18a0bd6fb2e1cdd8a0e310ac86c3a19d23688a4394',
 '32e4b02482a7176a2a0a071cfc887661422a0f4976c4d2f3d915f589c31fd719',
 '43067f44d795c0571ae15f18a0bd6fb2e1cdd8a0e310ac86c3a19d23688a4394'];
const changes = join(out,'changes'), runs = join(out,'runs');
for (const dir of [changes,runs,join(out,'assets')]) mkdirSync(dir,{recursive:true});
execFileSync(process.execPath,['--require',join(root,'harness/deny-network.cjs'),join(here,'../changes.mjs'),changes]);
assert.equal(read(join(changes,'changed-decisions.csv')),read(join(here,'../changed-decisions.csv')));
const original = JSON.parse(read(join(changes,'changes.json')));
const study = JSON.parse(pinned(join(here,'../context-study.json'),original.summary.source));
const slots = ['single','history','reverse','update','exceptions'];
const jobs = study.tasks.map(job => describe(job,slots));
const refs = Object.fromEntries(slots.map(slot => [slot,Object.fromEntries(jobs.map(j=>[j.skill,j.versions[slot].expected]))]));
assert.deepEqual(refs.history,refs.reverse);
assert.equal(jobs.length,15);
const nemo=pinned(join(root,'integrations/nemo-gym/qwen-example.jsonl'),
 '73d50078b560f52f3d4b6c872085d877002eb8cd3ab8fa4ee504aca8c73167d4').trim().split('\n').map(s => JSON.parse(s));
const cases=['inspect27','inspect4','exgentic','nemo'];
const models=['Qwen3.8 27B','Qwen3 4B Instruct 2507','Qwen3.8 27B','Qwen3.8 27B'];
const frameworks=['Inspect AI','Inspect AI','Exgentic','NeMo Gym'];
const inspectRoot='https://github.com/WorkgradeAI/workgrade-inspect/blob/5132bdd85c2dbc12642c32585168d906d7c0ec7d/examples/';
const otherRoot='https://github.com/WorkgradeAI/workgrade-benchmarks/blob/51b91474479305f1e151ea9d04a87cd0b2bf32a8/integrations/';
const csv=[['Model','Framework','Trial','Condition','Job','Task','Unit','Expected record','Expected amount','Expected action','Returned record','Returned amount','Returned action','Grade','Mismatch','Source']];
const setups = cases.map((key,index) => {
  const trials = [1,2,3].map(trial => {
    let rows,source;
    if (index<2) {
      const id = index?'qwen3-4b':'qwen3.8-27b';
      const file = id+'-0'+trial+'.json';
      const saved = JSON.parse(pinned(join(inspect,'examples',file),inspectHashes[index*3+trial-1]));
      assert.equal(saved.trial,trial);
      assert.equal(saved.task,'workgrade_inspect/workgrade_changing_instructions');
      rows=saved.responses;
      source=inspectRoot+file;
    } else if (key==='exgentic') {
      const file='exgentic/qwen-0'+trial+'.json';
      rows=JSON.parse(pinned(join(root,'integrations',file),exHashes[trial-1])).responses;
      source=otherRoot+file;
    } else {
      rows=nemo.filter(r=>r.run===trial);
      source=otherRoot+'nemo-gym/qwen-example.jsonl#L'+(1+(trial-1)*5)+'-L'+trial*5;
    }
    assert.deepEqual(rows.map(r=>r.condition),slots);
    const results = rows.map(row=>{
      const c=row.condition;
      const text=row.answer ?? JSON.stringify(row.submitted);
      const checked=score(text,refs[c]);
      assert.equal(checked.hits,row.correct);
      assert(!checked.reason);
      if (row.passed_by_job) assert.deepEqual(Object.fromEntries(checked.rows.map(r=>[r.id,r.ok])),row.passed_by_job);
      const answers=JSON.parse(text);
      const first=row.first_write ?? null;
      for (const r of checked.rows) {
        const j=jobs.find(job=>job.skill===r.id);
        assert.deepEqual(r.answer,answers[r.id]);
        csv.push([models[index],frameworks[index],trial,c,r.id,j.short,j.unit,...r.expected,...(r.answer??['','','']),r.ok?'Pass':'Miss',r.problem,source]);
      }
      const edits = {};
      if(first){
        for(const r of checked.rows) if(JSON.stringify(r.answer)!==JSON.stringify(first[r.id])){
          edits[r.id]=first[r.id]??null;
        }
      }
      return {condition:c,correct:checked.hits,answers,edits};
    });
    const total=results.reduce((n,r)=>n+r.correct,0);
    return {trial,source,total,results};
  });
  return {key,model:models[index],framework:frameworks[index],trials};
});
const totals = setups.map(s=>s.trials.map(t=>t.total));
assert.deepEqual(totals,[[69,72,70],[0,0,0],[66,71,66],[65,68,71]]);
assert.equal(csv.length,901);
const quote = v=>{
  const text=String(v??'');
  assert(!/^\s*[=\-+@]/u.test(text));
  return '"'+text.replaceAll('"','""')+'"';
};
writeFileSync(join(runs,'decisions.csv'),csv.map(r=>{
  assert.equal(r.length,16);
  return r.map(quote).join(',');
}).join('\n')+'\n');
const save = (path,d) => writeFileSync(path,JSON.stringify(d)+'\n');
save(join(runs,'trials.json'),{slots,setups});
save(join(out,'assets','jobs.json'),jobs);
// Share the independently recalculated jobs across both pages.
delete original.jobs;
save(join(changes,'changes.json'),original);
console.log('Rechecked 75 keys, 900 trial grades and 1,740 paired decisions.',totals);

const pages = {
  runs: {
    title:'Right arrival. Wrong number.',
    description:'An AI picked the right action 225 times and still missed 14 numbers. Explore 12 local tests on 15 simulated jobs and see exactly how each answer scored.',
    alt:'A crew arrives at 9:12. The form expects 72 minutes after 8 a.m. The model wrote 552.',
    caseTitle:'Crew arrival', resultsName:'trial scores',
  },
  changes:{
    title:'One fewer pass. 23 decisions changed.',
    description:'Putting records in reverse order changed 23 of 435 grades. See what happened on each job and compare with three identical prompts.',
    alt:'The total went from 396 to 395 correct. Twelve decisions went wrong and eleven improved.',
    caseTitle:'Dispatch queue', resultsName:'all changes',
  }
};
const scores=setups.map((s,i)=>{
  const kind=['One reply','One reply','Agent reply','Final file'][i];
  const buttons=s.trials.map(t=>`<td><button type="button" data-setup="${s.key}" data-trial="${t.trial}" aria-pressed="false" aria-label="${s.model}, ${s.framework}, trial ${t.trial}, ${t.total} of 75">${t.total}<small>/75</small></button></td>`).join('');
  return `<tr><th scope="row">${s.model}<span>${s.framework} · ${kind}</span></th>${buttons}</tr>`;
}).join('\n');
const {bothRight,bothWrong,checks:{signed}}=original.summary;
const counts=[bothRight,signed.lost,signed.gained,bothWrong];
const strip=counts.map((n,i)=>`<i class="s${i}"></i>`.repeat(n)).join('');
copyFileSync(join(root,'workgrade.svg'),join(out,'assets','workgrade.svg'));
for(const name of ['reader.js','reader.css']) copyFileSync(join(here,name),join(out,'assets',name));
for(const [key,meta] of Object.entries(pages)){
  const [body,method]=read(join(here,key+'.html')).split('<!-- method -->');
  const values={...meta,body,method,key,metadata:metadata(key),scores,strip,messages:'<i></i>'.repeat(96)};
  const render=src=>src.replace(/@@(\w+)@@/g,(_,k)=>{
    assert.equal(typeof values[k],'string');
    return values[k];
  });
  const html=render(render(read(join(here,'frame.html')))).replace('data-site="'+key+'"','data-site="'+key+'" aria-current="page"');
  assert(!html.includes('@@'));
  writeFileSync(join(out,key,'index.html'),html);
  copyFileSync(join(here,key+'.png'),join(out,key,'preview.png'));
}
