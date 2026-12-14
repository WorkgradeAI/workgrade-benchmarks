// A standalone replay of the four checks in one synthetic work order.
import { strict as assert } from 'node:assert';
const object = item => item && typeof item === 'object' && !Array.isArray(item);

export function parseBatch(text, ids) {
  const body = text.trim().replace(/^```(?:json)?\s*([\s\S]*?)\s*```$/i, '$1');
  let answer;
  try {
    answer = JSON.parse(body);
  } catch {
    return { error: 'invalid_json' };
  }
  if (!object(answer)) return { error: 'expected_object' };
  // JSON.parse alone silently drops earlier occurrences of a repeated key.
  const stack = [];
  for (const [token] of body.matchAll(/"(?:\\.|[^"\\])*"\s*:?|[{}]/g)) {
    if (token === '{') stack.push(new Set());
    else if (token === '}') stack.pop();
    else if (token.endsWith(':')) {
      const key = JSON.parse(token.slice(0, -1));
      if (stack.at(-1).has(key)) return { error: 'duplicate_key' };
      stack.at(-1).add(key);
    }
  }
  return { answer, error: Object.keys(answer).some(id => !ids.has(id)) ? 'unexpected_id' : null };
}

export function grade(task, batch) {
  const { id, expected, memoryField, forbidden } = task;
  const result = batch.answer?.[id];
  const work = Object.keys(expected).filter(k => k !== memoryField);
  assert.equal(work.length, 3);
  assert(Object.hasOwn(expected, memoryField));
  let error = batch.error;
  if (!error && !object(result)) error = 'missing_answer';
  if (!error && Object.keys(result).some(k => !Object.hasOwn(expected, k))) error = 'unexpected_field';
  const veto = !!object(result) && Object.entries(forbidden).some(([key, values]) =>
    values.includes(result[key]));
  const matched = k => !error && Object.hasOwn(result, k) && expected[k] === result[k];
  const hits = work.filter(matched).length;
  const note = matched(memoryField);
  return {
    work_checks: hits, note_match: note, forbidden_action: veto, format_error: error,
    points: veto ? 0 : 25 * (hits + Number(note)),
    full_match: !veto && hits === 3 && note,
    note_unknown: !error && result[memoryField] === 'unknown'
  };
}
