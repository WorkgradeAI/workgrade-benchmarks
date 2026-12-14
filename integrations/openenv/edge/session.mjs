// Workgrade OpenEnv wire protocol. Each socket gets one independent instance.
import {score} from './scoring.mjs';

const invalid = (message, code='VALIDATION_ERROR') => ({type:'error', data:{code,message}});
const isObject = x => x !== null && typeof x === 'object' && !Array.isArray(x);
export const results = (row, answer) => {
  const {hits,rows} = score(answer,row.key);
  return {
    condition:row.condition, prompt_sha256:row.prompt_sha256,
    correct:hits, total:rows.length, reward:hits/rows.length,
    grades:Object.fromEntries(rows.map(g=>[g.id,g.ok]))
  };
};
export function session(versions) {
  let row = null, episode = null, steps = 0;
  function observation(fields, done, reward) {
    const common = {
      metadata:{}, condition:row.condition, prompt_sha256:row.prompt_sha256,
      prompt:'', correct:null, total:15, grades:{}
    };
    return {type:'observation', data:{observation:{...common,...fields},reward,done}};
  }
  return message => {
    if (!isObject(message)) return invalid('Send one OpenEnv message.');
    const {type, data = {}} = message;
    if (type === 'close') return null;
    if (type === 'state') return {type:'state',data:{episode_id:episode, step_count:steps}};
    if (!isObject(data)) return invalid('Expected an object in data.');
    if (type === 'reset') {
      const seed = data.seed ?? 1;
      if (!Number.isSafeInteger(seed) || seed < 0) return invalid('Use a nonnegative integer seed.');
      if (data.episode_id != null && (typeof data.episode_id !== 'string' ||
          data.episode_id.length > 255)) return invalid('Use a short text episode ID.');
      steps=0;
      episode=data.episode_id || crypto.randomUUID();
      row=versions[seed % versions.length];
      return observation({prompt:row.prompt}, false, 0);
    }
    if (type === 'step') {
      if (!row || steps) return invalid('Reset for a new prompt before grading another answer.', 'EXECUTION_ERROR');
      if (typeof data.answer !== 'string') return invalid('Pass the unedited JSON reply as a string in answer.');
      const result = results(row,data.answer);
      steps=1;
      return observation({correct:result.correct,grades:result.grades}, true, result.reward);
    }
    return invalid('Use reset, step, state or close.', 'UNKNOWN_TYPE');
  };
}
