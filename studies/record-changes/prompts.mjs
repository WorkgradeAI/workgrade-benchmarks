// Export only the five distinct text inputs and grading keys from this public study.
import { strict as assert } from 'node:assert';
import { createHash } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
import './check.mjs';

if (process.argv.length !== 3) throw new Error('Supply the name of a new JSON Lines file.');
const load = name => readFile(new URL(name, import.meta.url), 'utf8');
const sha = text => createHash('sha256').update(text).digest('hex');
const raw = await load('context-study.json');
assert.equal(sha(raw), JSON.parse(await load('research-receipt.json')).payload.study_sha256);
const { prompts, calls, tasks, models } = JSON.parse(raw);
const seen = new Set();
const records = ['single', 'history', 'reverse', 'update', 'exceptions'].map(condition => {
  const slots = condition === 'history' ? ['history', 'repeat2', 'repeat3'] : [condition];
  const matches = calls.filter(c => slots.includes(c.variant));
  const prompt_sha256 = matches[0].prompt_sha256;
  assert.equal(matches.length, slots.length * models.length);
  assert(matches.every(c => c.prompt_sha256 === prompt_sha256));
  const prompt = prompts[prompt_sha256];
  assert.equal(sha(prompt), prompt_sha256);
  assert(!seen.has(prompt_sha256));
  seen.add(prompt_sha256);
  const key = Object.fromEntries(tasks.map(t => [t.skill, t.versions[condition].expected]));
  assert.equal(Object.keys(key).length, 15);
  for (const c of matches) {
    for (const g of c.grades ?? []) {
      assert.equal(g.passed, JSON.stringify(g.value) === JSON.stringify(key[g.skill]));
    }
  }
  return { condition, prompt, prompt_sha256, expected_json: JSON.stringify(key) };
});
assert.equal(seen.size, Object.keys(prompts).length);
await writeFile(process.argv[2], records.map(r => JSON.stringify(r)).join('\n') + '\n', { flag: 'wx' });
console.log('Exported five prompts, each with 15 work orders and a separate answer key.');
