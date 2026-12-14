// Compare every page and study filter against the unmodified public score file.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {selectResults,source} from '../edge/results.mjs';

const d=process.argv[2] ? JSON.parse(readFileSync(process.argv[2],'utf8')) :
  await (await fetch(source)).json();
const menu=selectResults(d);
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
console.log('Verified',total,'published results, every study filter and all',ids.size,'model labels.');
