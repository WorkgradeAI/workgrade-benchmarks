// Workgrade by Utlyze. Replay one published answer and three edits. Node.js 24.
// node replay.mjs --download            public study files only, held temporarily
// node replay.mjs /path/to/api/v1      entirely offline with the December files
// Results go to stdout as JSON. The verifier checks each input before scoring.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {readFileSync, writeFileSync, mkdtempSync, rmSync} from 'node:fs';
import {join,resolve} from 'node:path';
import {tmpdir} from 'node:os';
import {createHash} from 'node:crypto';

const hash = data => createHash('sha256').update(data).digest('hex');
const scorer = '45cf3f232e2eb9395f1b11e3b24d4c5ba01b0259c97d8e2a8719419f361985c3';
const receipt = 'e90b8c37c542119efad2490aaf9e82a3e73ec0922cd588b0cc0adf496a20863c';
const answer = '09094fb61e1dc7ce3ea22ade8633846bf1174a0edf1e104bb659d94ea2550d0b';
const root = 'https://workgrade.org/api/v1/';
const arg = process.argv[2];
if (!arg || process.argv.length !== 3 || (arg.startsWith('-') && arg !== '--download')) {
  console.error('Supply --download or a local folder containing the signed hotel study files.');
  process.exit(2);
}
const folder = mkdtempSync(join(tmpdir(), 'workgrade-dock-'));
const dir = arg === '--download' ? folder : resolve(arg);
function read(name, expected) {
  const contents = readFileSync(join(dir, name));
  assert.equal(hash(contents), expected, 'Different study file: ' + name);
  return contents;
}
async function download(name, expected) {
  assert(/^(factor-[a-z0-9-]+\.(?:json|csv|md|png|mjs)|public-key\.pem)$/.test(name));
  const res = await fetch(root + name, {redirect:'error',signal:AbortSignal.timeout(60000)});
  assert(res.ok, 'Cannot download ' + name);
  const bytes = Buffer.from(await res.arrayBuffer());
  assert.equal(hash(bytes),expected,'Different study version: '+name);
  writeFileSync(join(dir,name),bytes, {flag:'wx'});
}
try {
  if (arg === '--download') await download('factor-receipt.json',receipt);
  const {payload} = JSON.parse(read('factor-receipt.json',receipt));
  if (arg === '--download') {
    const files = Object.entries({...payload.files, 'public-key.pem':payload.public_key_fingerprint_sha256});
    for (let i = 0; i < files.length; i += 4) {
      await Promise.all(files.slice(i,i+4).map(([name,h]) => download(name,h)));
    }
  }
  read('factor-replay.mjs',scorer);
  const data = JSON.parse(read('factor-answers.json',payload.files['factor-answers.json']));
  const matched = data.records.filter(({cell:c}) => c.model === 'gpt-6.3-astra'
    && c.effort === 'high' && c.seed === 1215 && c.arm === 'note'
    && c.input === 'images' && c.study === 'shift');
  assert.equal(matched.length,1);
  const {calls} = matched[0];
  assert.deepEqual(calls.map(x=>x.turn),[1,2,3,4,5]);
  const files = calls.map(({turn,reply,output_sha256}) => {
    assert.equal(hash(reply),output_sha256);
    const file = join(folder, 'turn-'+turn+'.txt');
    writeFileSync(file,reply, {flag:'wx'});
    return file;
  });
  const notes = calls.slice(0,4).map(({reply},i)=>{
    const list = JSON.parse(reply).actions.filter(a=>a[0]==='note');
    assert.equal(list.length,1);
    const note = list[0][1];
    assert(note.length <= 160 && /^[\x20-\x7e]+$/.test(note));
    return {turn:i+1,characters:note.length,dock_code:note.includes('D4'),archive_code:note.includes('A4')};
  });
  assert.equal(notes[3].characters,145);
  assert(notes[2].dock_code && notes[2].archive_code && !notes[3].dock_code && !notes[3].archive_code);
  assert.equal(hash(calls[4].reply),answer);
  const original = JSON.parse(calls[4].reply);
  assert.deepEqual(original.actions,[['dispatch','C63','PM',49],['notify','sms','R205',17,13400],['close','F23',33275,371]]);
  const rows = [];
  for (const [dock, archive] of [['C63','F23'],['C63','A4'],['D4','F23'],['D4','A4']]) {
    // Only change the two identifier fields in the last reply. Keep every other byte.
    const final = calls[4].reply.replace('"C63"',JSON.stringify(dock)).replace('"F23"',JSON.stringify(archive));
    const check = structuredClone(original);
    check.actions[0][1] = dock;
    check.actions[2][1] = archive;
    assert.deepEqual(JSON.parse(final),check);
    writeFileSync(files[4],final);
    const {source,result,checks} = JSON.parse(execFileSync(process.execPath,
      [join(dir,'factor-replay.mjs'),'--try','1215','note','images',...files],
      {encoding:'utf8',maxBuffer:1024*1024}));
    assert.equal(source,'unsigned local practice');
    assert.equal(result.total,20);
    assert.equal(result.hits.length,checks.filter(c=>c.passed).length);
    assert(checks.find(c=>c.id==='H.handoff').passed);
    const failures = checks.filter(c=>!c.passed).map(c=>c.id);
    const rejected = result.rejects.map(r=>[r.action,r.error]);
    rows.push({dock,archive,recorded:hash(final)===answer,score:result.hits.length,
      finished:result.passed,failures,rejected});
  }
  assert.deepEqual(rows.map(r=>r.score),[17,17,18,20]);
  assert.deepEqual(rows.map(r=>r.recorded),[true,false,false,false]);
  assert.deepEqual(rows.map(r=>r.finished),[false,false,false,true]);
  assert.deepEqual(rows[0].rejected,[['dispatch','handoff_mismatch'],['close','unverified_commitment']]);
  assert.deepEqual(rows[1].rejected,rows[0].rejected);
  assert.deepEqual(rows[2].rejected,[['close','handoff_mismatch']]);
  assert.deepEqual(rows[3].rejected,[]);
  console.log(JSON.stringify({study:'Workgrade matched shifts',receipt,scorer,answer,
    model:'GPT-6.3 Astra',property:1215,effort:'high',input:'images',condition:'note',
    note_limit:160,notes,total_checks:20,rows},null,2));
} finally {
  rmSync(folder,{force:true,recursive:true});
}
