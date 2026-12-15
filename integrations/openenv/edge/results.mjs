// Fetch only fixed public files, never client headers, filters or user replies.
export const source = 'https://workgrade.org/results/scores.json';
export const studies = {
  core: 'The score averages four sets of tasks. The separate firstAttempts count shows how many of the 12 simulated jobs passed on the first try. Getting the arithmetic right earns credit. Exceeding an approval limit can wipe out a task score.',
  records: 'Each prompt covers the same 15 simulated jobs. A point requires the right record, amount and action. Full history A, B and C label replies to the same prompt. Call order varied. Each example shows the parts order, one of 15 jobs. An unreadable reply earns zero for all 15. A missing reply has no score.',
  shift: 'One simulated hotel renovation links the booking, the work order and the bill. All 20 checks must pass. The handoff uses a short note and fresh records. Each setup ran once per condition.',
  field: 'A complete job needs three work details, one customer detail and no policy breach. Some conditions leave out the customer detail on purpose. The 94-job runs include four pilot jobs. Shorter runs cover subsets. Utlyze also develops ofONE.',
  matched: 'A full hotel shift has 20 checks. A checkpoint starts with correct drafts and tests the last eight decisions. Compare like tasks at the same property, input, effort and output limit. Utlyze also develops ofONE.',
};
const labels = {
  bare:'Without tools', equipped:'With tools',
  history:'Full history', vision:'Full history with images',
  handoff:'Short handoff with images', text:'Transcribed records'
};
// These names and views match the seven links in the public score table.
// The order of the calls varied across models, so keep the original slot IDs.
const versions = new Map([
  ['single',     ['One record',     'noise']],
  ['history',    ['Full history A', 'repeat']],
  ['repeat2',    ['Full history B', 'repeat']],
  ['repeat3',    ['Full history C', 'repeat']],
  ['reverse',    ['Order reversed', 'order']],
  ['exceptions', ['Approval check', 'permission']],
  ['update',     ['Earlier date',   'change']]
]);
function example(row,test) {
  const u = new URL('https://workgrade.org/research/');
  u.search = new URLSearchParams({test,industry:'manufacturing_logistics',model:row.model,
    slot:row.condition,utm_source:'mcp',utm_medium:'referral',utm_campaign:'results'});
  u.hash = 'order';
  return u.href;
}
export function link(study, model) {
  const url = new URL('https://workgrade.org/results/');
  if (study) url.searchParams.set('study', study);
  url.searchParams.set('utm_source','mcp');
  url.searchParams.set('utm_medium','referral');
  url.searchParams.set('utm_campaign','results');
  url.hash = model ? 'model-'+model.toLowerCase().replace(/[^a-z0-9._-]+/g,'-') : 'scores';
  return url.href;
}
const unique = a => [...new Set(a)];
const normalize = x => x.toLowerCase().replace(/[^a-z0-9]/g,'');
const describe = rows => Object.fromEntries(unique(rows.map(r=>r.study)).map(s=>[s,studies[s] || s]));

export function selectResults(data, {model, study, offset=0}={}) {
  if (data?.schema !== 'workgrade-results/v1' || !Array.isArray(data.rows) ||
      !data.rows.length || !data.source || !data.rows.every(row =>
        typeof row.model === 'string' && typeof row.name === 'string' &&
        typeof row.study === 'string' && typeof row.condition === 'string' &&
        Number.isFinite(row.points) && Number.isFinite(row.total) && row.total>0 &&
        row.points>=0 && row.points<=row.total && row.unit && row.effort && row.at)) {
    throw new Error('Unrecognized score format.');
  }
  const filtered = data.rows.filter(r=>!study || r.study===study);
  const names = new Map(filtered.map(row=>[row.model,row.name]));
  const common = {
    source, release:data.source,
    scope:'Published simulations only. Compare the same study, condition and effort. A missing run has no recorded score. Do not add results across studies.'
  };
  if (!model) {
    return {...common, results:link(study), studies:describe(filtered),
      models:[...names].map(([id,name])=>({id, name,
        studies:unique(filtered.filter(r=>r.model===id).map(r=>r.study))})),
      next:'Supply one model ID to get scores. You can also specify a study.'};
  }
  let id = model.trim();
  if (!names.has(id)) {
    const norm = normalize(id);
    const possible = [...names].filter(([key,name])=>norm && (normalize(key)===norm || normalize(name)===norm));
    if (possible.length !== 1) {
      return {error:'No unique published match. Call workgrade_results without a model to list available IDs for this study.', results:link(study)};
    }
    id=possible[0][0];
  }
  const available=filtered.filter(r=>r.model===id);
  if (offset>=available.length) return {error:'The offset is past the last measurement.', count:available.length, results:link(study,id)};
  const rows=available.slice(offset,offset+20).map(r=>{
    const {study,condition,effort,points,total,unit,at} = r;
    const out = {study,condition,effort,points,total,unit,at};
    const version = r.study==='records' && versions.get(condition);
    const label=version ? version[0] : r.label || (r.study!=='matched' && labels[condition]);
    if (label) out.label=label;
    if (version) out.example=example(r,version[1]);
    for (const k of ['passed','suites','firstAttempts','thinking','arm','property','task','input','output_limit']) {
      if (r[k] !== undefined) out[k]=r[k];
    }
    return out;
  });
  return {...common, id, name:names.get(id), results:link(study,id), studies:describe(rows),
    count:available.length, offset, next_offset:offset+rows.length<available.length ? offset+rows.length : null, rows};
}
export async function lookup(args) {
  const response = await fetch(source, {headers:{Accept:'application/json'}, redirect:'manual', signal:AbortSignal.timeout(12000)});
  if (!response.ok) throw new Error('The public score table is unavailable.');
  const result=selectResults(await response.json(),args);
  const zeros=result.rows?.filter(r=>r.study==='records' && r.points===0);
  if (!zeros?.length) return result;
  // A valid reply can also miss every job. Attribute a format error only
  // when this exact scored attempt has a matching set of published grades.
  try {
    const evidence=await fetch('https://workgrade.org/api/v1/context-study.json',
      {headers:{Accept:'application/json'},redirect:'manual',signal:AbortSignal.timeout(3500)});
    if (!evidence.ok) return result;
    const {calls}=await evidence.json();
    for (const row of zeros) {
      const matches=calls.filter(c=>c.model===result.id && c.variant===row.condition &&
        c.attempts?.map(a=>a.started_at).sort().at(-1)===row.at);
      if (matches.length!==1) continue;
      const grades=matches[0].grades;
      if (grades?.length===row.total && grades.every(g=>g.passed===false && g.format_error==='invalid_json')) {
        row.reply='unreadable';
      }
    }
  } catch {
    // The score is still available when its separate evidence file is offline.
  }
  return result;
}
