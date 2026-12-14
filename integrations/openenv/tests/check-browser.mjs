// Compare the browser and WebSocket implementation with all original signed grades.
import { strict as assert } from 'node:assert';
import { readFileSync } from 'node:fs';
import { resolve,join } from 'node:path';
import {pathToFileURL} from 'node:url';

const dir = resolve(process.argv[2]);
const {session,results} = await import(pathToFileURL(join(dir,'worker/session.mjs')));
const {practice} = await import(pathToFileURL(join(dir,'worker/catalog.mjs')));
const text = path => readFileSync(path,'utf8');
const study = JSON.parse(text(new URL('../../../studies/record-changes/context-study.json',import.meta.url)));
for (const folder of ['pages','static']) {
  assert.deepEqual(JSON.parse(text(join(dir,folder,'practice-data.json'))), practice);
  assert.equal(text(join(dir,folder,'assets/scoring.mjs')),text(join(dir,'worker/scoring.mjs')));
}
const talk=session(practice.versions);
let n=0, passed=0, skipped=0;
for (const c of study.calls) {
  if (!c.grades) {skipped++; continue;}
  const v=practice.versions.find(r=>r.prompt_sha256===c.prompt_sha256);
  const start=talk({type:'reset', data:{seed:v.seed, episode_id:c.variant}}).data;
  assert.equal(start.observation.prompt,study.prompts[c.prompt_sha256]);
  assert.equal(start.done,false);
  const expected=Object.fromEntries(c.grades.map(g=>[g.skill,g.passed]));
  const end=talk({type:'step',data:{answer:c.answer}}).data;
  assert.equal(end.done,true);
  assert.deepEqual(end.observation.grades,expected);
  assert.deepEqual(results(v,c.answer).grades,expected);
  assert.equal(end.reward,end.observation.correct/15);
  assert.deepEqual(talk({type:'state'}).data,{step_count:1,episode_id:c.variant});
  assert.equal(talk({type:'step',data:{answer:c.answer}}).type,'error');
  n+=Object.keys(expected).length;
  passed+=end.observation.correct;
}
assert.deepEqual([n,passed,skipped],[3075,2786,5]);
for (const v of practice.versions) {
  const answer=JSON.stringify(v.key);
  assert.equal(results(v, answer).reward,1);
  for(const bad of ['[]','null','{}',answer.slice(0,-1)+',"extra":[]}','{"con03":null,'+answer.slice(1)]) {
    assert.equal(results(v,bad).reward,0);
  }
}
console.log("All 3,075 original grades matched in the browser scorer and the OpenEnv connection.");
