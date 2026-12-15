// Fetch only fixed public files, never client headers, filters or user replies.
export const source = 'https://workgrade.org/results/scores.json';
export const studies = {
  core: 'The score averages four sets of tasks. The separate firstAttempts count shows how many of the 12 simulated jobs passed on the first try. Getting the arithmetic right earns credit. Exceeding an approval limit can wipe out a task score.',
  records: 'Each prompt covers the same 15 simulated jobs. A point requires the right record, amount and action. Full history A, B and C label replies to the same prompt. Call order varied. The “at” timestamp marks the start of the final attempt. Each example shows the parts order. When available, “misses” links to the jobs that lost credit. An unreadable reply earns zero for all 15. A missing reply has no score.',
  shift: 'One simulated hotel renovation links the booking, the work order and the bill. All 20 checks must pass. The handoff uses a short note and fresh records. Each setup ran once per condition.',
  field: 'Points count complete jobs. Each needs three work answers, one customer detail and no policy breach. Brief only and Tools withheld the note. Answering “unknown” followed instructions but earned no recall credit. The 94-job runs include four pilots. The 24-job runs use a subset. Each guestExample opens one room request with the selected setup first. Its 0–100 score gives partial credit. Model chooses tools compares asking for history with automatic delivery from the same ofONE lookup. Utlyze also develops ofONE.',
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
function example(row,test,industry='manufacturing_logistics') {
  const u = new URL('https://workgrade.org/research/');
  u.search = new URLSearchParams({test,industry,model:row.model,
    slot:row.condition,utm_source:'mcp',utm_medium:'referral',utm_campaign:'results'});
  u.hash = 'order';
  return u.href;
}
// The same guest order is in both sets. Keep the raw condition and label so
// existing score-table consumers can continue to join rows without changes.
const fieldModes = new Map([
  ['baseline', ['withheld','memory',94]], ['memory', ['supplied','baseline',94]],
  ['tools', ['withheld','combined',94]],  ['combined', ['supplied','tools',94]],
  // A request replays the same recorded lookup as the paired gateway.
  ['requested', ['model chooses tools','lookup-ofone_provider_pair',24]],
  ['lookup-recency', ['search','lookup-sqlite_fts5',24]],
  ...['sqlite_fts5','gbrain_keyword','hindsight_chunks','nomic_dense','ofone_lexical',
      'ofone_hybrid','ofone_temporal','ofone_provider_pair'].map(key=>
        ['lookup-'+key,['search','lookup-recency',24]])
]);
function guestContext(row,available) {
  const mode=fieldModes.get(row.condition);
  if (!mode || row.total!==mode[2] || row.unit!=='jobs') return {};
  const [customerNote,peer]=mode;
  const same=r=>r.study==='field' && r.total===row.total && r.effort===row.effort &&
    r.unit===row.unit && r.model===row.model;
  // The explorer selects by model and condition only. Omit a link if it
  // cannot identify both runs without guessing.
  const uniqueRun=condition=>{
    const matches=available.filter(r=>r.study==='field' && r.condition===condition);
    return matches.length===1 && same(matches[0]);
  };
  if (row.model.includes(',') || !uniqueRun(row.condition) || !uniqueRun(peer)) return {customerNote};
  const u=new URL('https://workgrade.org/benchmarks/');
  u.search=new URLSearchParams({industry:'hospitality',task:'hos04',metric:'recall',
    a:row.model+','+row.condition,b:row.model+','+peer,
    utm_source:'mcp',utm_medium:'referral',utm_campaign:'results'});
  u.hash='trial';
  return {customerNote,guestExample:u.href};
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

// Resolve names against the full table first. Otherwise a study filter can
// silently swap a setup for a different one with a similar name.
function resolveModel(aliases,query) {
  const name=query.trim().toLowerCase();
  if (!name) return;
  const ids=[...aliases.keys()];
  const exact=ids.filter(id=>id.toLowerCase()===name);
  if (exact.length) return exact.length===1 ? exact[0] : undefined;
  const named=ids.filter(id=>[...aliases.get(id)].some(a=>a.toLowerCase()===name));
  if (named.length) return named.length===1 ? named[0] : undefined;
  const short=normalize(name);
  if (!short) return;
  const near=ids.filter(id=>[id,...aliases.get(id)].some(a=>normalize(a)===short));
  return near.length===1 ? near[0] : undefined;
}

export function selectResults(data, {model, study, offset=0}={}) {
  if (data?.schema !== 'workgrade-results/v1' || !Array.isArray(data.rows) ||
      !data.rows.length || !data.source || !data.rows.every(row =>
        typeof row.model === 'string' && typeof row.name === 'string' &&
        typeof row.study === 'string' && typeof row.condition === 'string' &&
        Number.isFinite(row.points) && Number.isFinite(row.total) && row.total>0 &&
        row.points>=0 && row.points<=row.total && row.unit && row.effort && row.at)) {
    throw new Error('Unrecognized score format.');
  }
  if (study!==undefined && (typeof study!=='string'||!Object.hasOwn(studies,study))) {
    return {error:'Unknown study. Omit the study to list available results.',results:link()};
  }
  if (!Number.isSafeInteger(offset)||offset<0) return {error:'Choose a nonnegative whole-number offset.',results:link(study)};
  if (model!==undefined && typeof model!=='string') return {error:'Use a model ID or full name.',results:link(study)};
  const aliases=new Map(), byModel=new Map();
  for (const row of data.rows) {
    if (!aliases.has(row.model)) aliases.set(row.model,new Set());
    aliases.get(row.model).add(row.name);
    if (study && row.study!==study) continue;
    if (!byModel.has(row.model)) byModel.set(row.model,[]);
    byModel.get(row.model).push(row);
  }
  // The score table uses each model's first published name as the card title.
  const title=id=>aliases.get(id).values().next().value;
  const common = {
    source, release:data.source,
    scope:'Published simulations only. Compare the same study, condition and effort. A missing run has no recorded score. Do not add results across studies.'
  };
  if (model===undefined) {
    return {...common, results:link(study), studies:describe([...byModel.values()].flat()),
      models:[...byModel].map(([id,rows])=>({id, name:title(id), count:rows.length,
        studies:unique(rows.map(r=>r.study))})),
      next:'Supply one model ID to get scores. You can also specify a study.'};
  }
  const id=resolveModel(aliases,model);
  if (!id) return {error:'No unique published match. Call workgrade_results without a model to list available IDs for this study.', results:link(study)};
  const available=byModel.get(id);
  if (!available) return {error:'This model has no scores in the selected study. Omit the study to see its results.',id,results:link(undefined,id)};
  if (offset>=available.length) return {error:'The offset is past the last measurement.', count:available.length, results:link(study,id)};
  const rows=available.slice(offset,offset+20).map(r=>{
    const {study,condition,effort,points,total,unit,at} = r;
    const out = {study,condition,effort,points,total,unit,at};
    if (r.name!==title(id)) out.modelLabel=r.name;
    const version = r.study==='records' && versions.get(condition);
    const label=version ? version[0] : r.label || (r.study!=='matched' && labels[condition]);
    if (label) out.label=label;
    if (study==='field') Object.assign(out,guestContext(r,available));
    if (version) out.example=example(r,version[1]);
    for (const k of ['passed','suites','firstAttempts','thinking','arm','property','task','input','output_limit']) {
      if (r[k] !== undefined) out[k]=r[k];
    }
    return out;
  });
  const studyCounts={};
  for (const r of available) studyCounts[r.study]=(studyCounts[r.study]||0)+1;
  const records=available.filter(r=>r.study==='records');
  if (records.length && records.every(r=>versions.has(r.condition))) {
    const published=new Set(records.map(r=>r.condition));
    common.recordCoverage={conditions:versions.size,scored:published.size,missing:[...versions.keys()].filter(k=>!published.has(k))};
    common.packetScoringNote='https://github.com/WorkgradeAI/workgrade-benchmarks/blob/2598e4eb3e7c12531fb7c8abb8577a938dfa18e4/studies/record-changes/packet.md';
  }
  return {...common, id, name:title(id), results:link(study,id), studies:describe(available),studyCounts,
    count:available.length, offset, next_offset:offset+rows.length<available.length ? offset+rows.length : null, rows};
}
export async function lookup(args) {
  const response = await fetch(source, {headers:{Accept:'application/json'}, redirect:'manual', signal:AbortSignal.timeout(12000)});
  if (!response.ok) throw new Error('The public score table is unavailable.');
  const result=selectResults(await response.json(),args);
  const incomplete=result.rows?.filter(r=>r.study==='records' && r.points<r.total && versions.has(r.condition));
  if (!incomplete?.length) return result;
  // Include evidence only for the same published attempt and score. A valid
  // answer can also miss every job, so zero alone cannot identify a parse error.
  try {
    const evidence=await fetch('https://workgrade.org/api/v1/context-study.json',
      {headers:{Accept:'application/json'},redirect:'manual',signal:AbortSignal.timeout(3500)});
    if (!evidence.ok) return result;
    const {calls,tasks=[]}=await evidence.json();
    const jobs=new Map(tasks.map(t=>[t.skill,t]));
    for (const row of incomplete) {
      const matches=calls.filter(c=>c.model===result.id && c.variant===row.condition &&
        c.attempts?.map(a=>a.started_at).sort().at(-1)===row.at);
      if (matches.length!==1) continue;
      const grades=matches[0].grades;
      if (!Array.isArray(grades) || grades.length!==row.total || grades.some(g=>typeof g.passed!=='boolean') ||
          grades.filter(g=>g.passed).length!==row.points) continue;
      if (grades.every(g=>g.passed===false && g.format_error==='invalid_json')) {
        row.reply='unreadable';
        continue;
      }
      if (jobs.size!==row.total || new Set(grades.map(g=>g.skill)).size!==row.total ||
          !grades.every(g=>jobs.get(g.skill)?.slug && jobs.get(g.skill).title && !g.format_error)) continue;
      const test=versions.get(row.condition)[1];
      row.misses=grades.filter(g=>!g.passed).map(g=>{
        const job=jobs.get(g.skill);
        return {job:job.title,evidence:example({model:result.id,condition:row.condition},test,job.slug)};
      });
    }
  } catch {
    // The score is still available when its separate evidence file is offline.
  }
  return result;
}
