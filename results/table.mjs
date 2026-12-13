import fs from 'node:fs';
import assert from 'node:assert/strict';
import {readBundle,checkBundle} from './verify.mjs';
const read = name => fs.readFileSync(new URL(name,import.meta.url),'utf8');
const bundle=await readBundle(read);
assert.ok((await checkBundle(bundle)).valid);
const suites=Object.values(JSON.parse(bundle.catalogText).suites);
const ids=Object.keys(suites[0].models).sort();
console.log('| Model ID | Without tools /100 | With tools /100 | Thinking level, without / with |');
console.log('| --- | ---: | ---: | --- |');
for (const id of ids) {
 const cells=suites.map(s=>s.models[id]);
 if (!cells.every(c=>c?.status==='measured'&&c.source==='eval_live')) continue;
 const mean=k=>cells.every(c=>Number.isFinite(c[k]))?(cells.reduce((a,c)=>a+c[k],0)/cells.length).toFixed(2):'Unmeasured';
 const effort=k=>[...new Set(cells.map(c=>c[k]||'Unreported'))].join(', ');
 console.log('| '+[id,mean('bare_score'),mean('equipped_score'),effort('effort_tier')+' / '+(mean('equipped_score')==='Unmeasured'?'Unmeasured':effort('equipped_effort_tier'))].join(' | ')+' |');
}
