// Read the public table once per lookup. Only the fixed, anonymous GET travels
// upstream. Queries, model replies and client headers stay out of that request.
export const source = 'https://workgrade.org/results/scores.json';
export const studies = {
  core: 'We averaged four sets of scores over 12 simulated business tasks. Getting the arithmetic right earns credit. Exceeding an approval limit can wipe out a task score.',
  records: 'Fifteen work orders share one prompt. A decision counts only if the model picks the right record, calculates the amount and takes the right next step. The versions reuse the same jobs.',
  shift: 'One simulated hotel renovation links the booking, the work order and the bill. All 20 checks must pass. The handoff uses a short note and fresh records. Each setup ran once per condition.',
  field: 'A complete job needs three work details, one customer detail and no policy breach. Some conditions leave out the customer detail on purpose. The 94-job runs include four pilot jobs. Shorter runs cover subsets. Utlyze also develops ofONE.',
  matched: 'A full hotel shift has 20 checks. A checkpoint starts with correct drafts and tests the last eight decisions. Compare like tasks at the same property, input, effort and output limit. Utlyze also develops ofONE.',
};
const labels = {
  bare:'Without tools', equipped:'With tools', single:'One applicable record',
  history:'Full history', reverse:'History in reverse order', update:'Effective date changed',
  exceptions:'Special approvals and withdrawals', repeat2:'Same full history, second run',
  repeat3:'Same full history, third run', vision:'Full history with images',
  handoff:'Short handoff with images', text:'Transcribed records'
};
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
    const label=r.label || (r.study!=='matched' && labels[condition]);
    if (label) out.label=label;
    for (const k of ['passed','suites','arm','property','task','input','output_limit']) {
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
  return selectResults(await response.json(),args);
}
