import fs from 'node:fs';
import assert from 'node:assert/strict';
import {readBundle, checkBundle} from './verify.mjs';

const read = name => fs.readFileSync(new URL(name, import.meta.url), 'utf8');
const bundle = await readBundle(read);
assert.ok((await checkBundle(bundle)).valid);
const catalog = JSON.parse(bundle.catalogText);
assert.equal(catalog.catalog_release, '1.0.0-wave1-live');
const suites = Object.values(catalog.suites);
assert.equal(suites.length, 4);
const ids = Object.keys(suites[0].models).sort();

// Wave 1 used three different scenarios in each suite. The published
// percentages are rounded. Check that each reconstructs a unique count.
function firstTries(percent) {
  const count = Math.round(3 * percent / 100);
  assert.ok(Number.isFinite(percent) && count >= 0 && count <= 3);
  assert.ok(Math.abs(100 * count / 3 - percent) <= 0.005);
  return count;
}

const absent = 'Unmeasured';
function setting(cells, equipped) {
  const key = equipped ? 'equipped_score' : 'bare_score';
  const rate = equipped ? 'equipped_pass_at_1' : 'pass_at_1';
  const level = equipped ? 'equipped_effort_tier' : 'effort_tier';
  if (cells.every(c => c[key] == null && c[rate] == null)) return [absent, absent, absent];
  assert.ok(cells.every(c => Number.isFinite(c[key])));
  const mean = cells.reduce((sum, c) => sum + c[key], 0) / cells.length;
  const passes = cells.reduce((sum, c) => sum + firstTries(c[rate]), 0);
  const labels = cells.map(c => (c[level] || 'Unreported') +
    (/enable_thinking\s*=\s*false/iu.test(c.quantization || '') ? ' (thinking off)' : ''));
  return [mean.toFixed(2), passes + '/12', [...new Set(labels)].join(', ')];
}

const print = values => console.log('| ' + values.join(' | ') + ' |');
print(['Model ID', 'No tools, points', 'First tries passed', 'With tools, points', 'First tries passed', 'Effort, without / with']);
print(['---', '---:', '---:', '---:', '---:', '---']);
for (const id of ids) {
  const cells = suites.map(s => s.models[id]);
  if (!cells.every(c => c?.status === 'measured' && c.source === 'eval_live')) continue;
  const [bare, barePass, bareLevel] = setting(cells, false);
  const [tools, toolPass, toolLevel] = setting(cells, true);
  print([id, bare, barePass, tools, toolPass, bareLevel + ' / ' + toolLevel]);
}
