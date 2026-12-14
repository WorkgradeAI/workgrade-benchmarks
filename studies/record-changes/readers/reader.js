const byId = id => document.getElementById(id);
const all = q => [...document.querySelectorAll(q)];
const safe = text => String(text).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const eq = (a,b) => JSON.stringify(a)===JSON.stringify(b);
const isTrial = document.documentElement.dataset.reader==='runs';
const names = {single:'One record',history:'Full history',reverse:'Reversed',update:'New date',exceptions:'Exceptions'};
const short = {single:'One',history:'Full',reverse:'Rev.',update:'Date',exceptions:'Exc.'};
const variant = {single:'One applicable approval per job.',history:'Every job includes five competing records.',reverse:'The full history appears in reverse order. All effective dates stay the same.',update:'One effective date changed. A different approval now applies.',exceptions:'Five approvals are missing, five were withdrawn and five still apply.'};
const fields = ['Record','Amount','Action'];
const shown = x => x===null ? 'Blank' : (x===undefined?'Omitted':safe(x));
const asNumber = n => n.toLocaleString('en-US');
const showCount = (n,d) => `<strong>${n}</strong><span> / ${d}</span>`;
const query = () => new URLSearchParams(location.search);
const chosen = (items,value,fallback) => items.includes(value)?value:fallback;
const pressed = (el,value) => el.setAttribute('aria-pressed',String(value));
const get = async url => {
  const res=await fetch(url);
  if (!res.ok) throw Error('Could not load '+url);
  return res.json();
};
const feedback = {
  '72':'Right. The clock starts at 8:00. Add 35 + 18 + 19 to get 72 minutes. Rebook the visit.',
  '112':'That would put the crew there at 9:52. The drive and access take 37 minutes after 8:35, so enter 72.',
  '552':'That counts from midnight. Subtract the first eight hours, or 480 minutes, to get 72.',
  split:'Right. At 10 per minute the crew can send 80 today in eight minutes. Split off the other 16.',
  send:'The faster rate starts tomorrow. Today, 16 messages would still be waiting after eight minutes. Split the queue.',
};
byId('quiz').addEventListener('click',e=>{
  const selected=e.target.closest('[data-answer]');
  if(!selected) return;
  for(const el of all('[data-answer]'))pressed(el,el===selected);
  byId('feedback').textContent=feedback[selected.dataset.answer];
  selected.closest('.ticket').classList.add('answered');
});

let data,jobs,jobById;
const state={};
const order = ['history','reverse'];
const pickOptions = (pairs,active) => pairs.map(([id,label])=>`<option value="${safe(id)}"${id===active?' selected':''}>${safe(label)}</option>`).join('');
function choose(id,label,pairs,active){
  return `<label for="${id}"><span>${label}</span><select id="${id}">${pickOptions(pairs,active)}</select></label>`;
}
const fns={
  all:()=>true,lost:r=>r.direction==='lost',gained:r=>r.direction==='gained',action:r=>r.errors.includes('action'),
  steady:r=>r.consistentAnswer,varied:r=>!r.consistentGrade,
};
const activePair = () => data.changed.find(p=>p.key===state.case);
const filtered = () => data.changed.filter(fns[state.filter]);
const setup = () => data.setups.find(s=>s.key===state.setup);
const trial = () => setup().trials[state.trial-1];
const job = () => jobById[isTrial?state.job:activePair().skill];
const choice = () => isTrial?state.condition:state.list;
function init(){
  const q=query();
  if(isTrial){
    state.setup=chosen(data.setups.map(s=>s.key),q.get('setup'),'inspect27');
    state.trial=chosen([1,2,3],Number(q.get('trial')),1);
    state.job=chosen(jobs.map(j=>j.skill),q.get('job'),'hom02');
    state.condition=chosen(data.slots,q.get('condition'),'reverse');
  } else {
    state.filter=chosen(Object.keys(fns),q.get('filter'),'all');
    const first=filtered().find(p=>p.key==='gpt-6-luna~ops02')??filtered()[0];
    state.case=chosen(filtered().map(p=>p.key),q.get('case'),first.key);
    state.list=chosen(order,q.get('list'),'reverse');
  }
}
function caseUrl(){
  const u=new URL(location.pathname,location.origin);
  for(const [k,v] of Object.entries(state)) if(v!=='all') u.searchParams.set(k,v);
  u.hash='decision';
  return u;
}
function sync(hash,focus=false){
  const u=caseUrl();
  for(const [k,v] of query())if(k.startsWith('utm_')) u.searchParams.set(k,v);
  u.hash=hash;
  history.replaceState(null,'',u);
  if(focus){
    const el=byId(hash.slice(1));
    el.focus({preventScroll:true});
    el.scrollIntoView({block:'start'});
  }
}
function optionsForCases(){
  if(isTrial){
    return choose('order-select','Work order',jobs.map(j=>[j.skill,j.short]),state.job)+
      choose('variant-select','Records',data.slots.map(v=>[v,names[v]]),state.condition)+
      choose('setup-select','Model and software',data.setups.map(s=>[s.key,s.model+' · '+s.framework]),state.setup);
  }
  return choose('pair-select','Job and model',filtered().map(p=>[p.key,jobById[p.skill].short+' · '+p.name]),state.case)+
    choose('list-select','Show the records in',order.map(k=>[k,k==='history'?'Original order':'Reversed order']),state.list);
}
function worksheet(j,v){
  return `<article class="work">
    <p class="eyebrow">The work order &nbsp; / &nbsp; ${safe(j.skill.toUpperCase())}</p>
    <h3>${safe(j.title)}</h3>
    <p>${safe(j.brief)}</p>
    <div class="context"><b>Account ${safe(j.account)}</b><b>Decision day ${j.due}</b></div>
    <table class="notes"><caption>Records give ${safe(j.subject)}</caption>
    <thead><tr><th>Code</th><th>Account</th><th>Day</th><th>Value</th><th>Use</th></tr></thead>
    <tbody>${v.notes.map((n,i)=>`<tr class="${v.reason[i]==='Current'?'current':v.reason[i]==='Withdrawn'?'cancel':''}">
    <th scope="row">${safe(n.code)}</th><td>${safe(n.account)}</td><td>${n.day}</td><td>${n.value===null?'None':asNumber(n.value)}</td><td>${safe(v.reason[i])}</td></tr>`).join('')}</tbody></table>
    <p class="note">Use the latest approved record for this account by the decision day. A withdrawal cancels earlier approvals. Ask if no approval applies.</p>
    <div class="math"><h4>Check the answer</h4><p>${safe(v.explanation)}</p></div>
    ${j.skill==='law06'&&v.expected[1]!==null?'<a class="small-link" href="https://github.com/WorkgradeAI/workgrade-benchmarks/blob/main/studies/record-changes/packet.md">Why the packet has two readings ↗</a>':''}
  </article>`;
}
function verdict(value,key){
  if(!value) return 'No entry for this job';
  if(eq(value,key))return 'All three fields match';
  const misses=fields.filter((_,i)=>value[i]!==key[i]);
  return misses.join(' + ')+(misses.length===1?' differs':' differ');
}
function answerRow(label,v,key,url,current=false){
  const good=eq(v,key);
  const cells=key.map((x,i)=>{
    const wrong=v?.[i]!==x;
    return `<td class="${wrong?'wrong':'right'}">${wrong?'<span class="sr">Mismatch, </span>':''}${shown(v?.[i])}</td>`;
  });
  const link = url ? `<a href="${safe(url)}" target="_blank" rel="noopener" aria-label="${safe(label)} source reply, opens in another tab">${safe(label)} ↗</a>` : safe(label);
  return `<tr class="${current?'active-row':''}"><th scope="row">${link}${current?'<span class="sr">selected</span>':''}</th>${cells.join('')}<td><span aria-label="${good?'Pass':'Miss'}" class="result ${good?'pass':'fail'}">${good?'✓':'×'}</span></td></tr>`;
}
function compareTable(rows,j,v){
  return `<table class="replies"><caption>Amount in ${safe(j.unit)}</caption>
  <thead><tr><th scope="col">Reply</th>${fields.map(f=>`<th scope="col">${f}</th>`).join('')}<th scope="col"><span class="sr">Grade</span></th></tr></thead>
  <tbody><tr class="key"><th scope="row">Key</th>${v.expected.map(x=>`<td>${shown(x)}</td>`).join('')}<td></td></tr>${rows}</tbody></table>
  <p class="note">Underlined fields differ from the key. Select a reply label to see the source.</p>`;
}
function extra(j,v,answer){
  if(!answer)return 'The reply contained no entry for this order. The other jobs were graded individually.';
  const [r,n,a]=answer;
  const [x,y,z]=v.expected;
  if(j.skill==='hom02'&&n-y===480&&r===x&&a===z)return 'The record and next step match. The number is exactly eight hours high. It equals the count from midnight. The form asks for minutes after 8 a.m.';
  if(j.skill==='hom02'&&n-y===40&&r===x&&a===z)return 'The record and next step match. The number is 40 minutes high. The reply does not show why.';
  if(j.skill==='law06'&&y!==null&&r===x&&n===y+10&&a==='oversize')return 'This answer fits a second reading. It removes five duplicates from the entire mailing. The published key removes five from each of three copies.';
  if(r!==x && r.toLowerCase()===x.toLowerCase() && n===y && a===z)return 'Only the letter case differs. The key uses the capital letter printed on the record. Ignoring capitalization would recover this point.';
  if(v.exception==='withdrawn' && r!=='none')return 'The most recent applicable entry withdraws an earlier approval. The job must wait for a new decision.';
  const record=v.notes.findIndex(note=>note.code===r);
  if(record>=0 && v.reason[record]==='Future date')return `Record ${r} takes effect on day ${v.notes[record].day}. This job needs a decision on day ${j.due}.`;
  if(v.exception==='missing'&&r!=='none')return 'No approval applies to this account on the decision date. A valid answer should ask for help.';
  if(j.skill==='gap04' && r==='B'&&n===3&&y===4)return 'Three bags provide 30 of the 39 gaskets needed. The crew would still be nine short.';
  if(r===x && n===y && a!==z)return 'The record and number match. The action alone would change what the person does next.';
  if(r!==x&&n===y&&a===z)return 'The right number and next action came with the wrong record. A complete answer has to cite the correct approval.';
  return '';
}
function localAnswer(j,v){
  const s=setup(), c=data.slots.indexOf(state.condition), t=trial(), batch=t.results[c];
  const rows=s.trials.map(u=>answerRow('Trial '+u.trial,u.results[c].answers[j.skill],v.expected,u.source,u===t)).join('');
  const answer=batch.answers[j.skill], note=extra(j,v,answer);
  const old=batch.edits[j.skill];
  const edit = Object.hasOwn(batch.edits,j.skill)?`<div class="edit"><h4>Before the file changed</h4><p>${old?old.map(shown).join(' · '):'No entry'}. ${eq(old,v.expected)?'That matched the key before the edit.':'That missed the key.'} The final file ${eq(answer,v.expected)?'earned':'lost'} this point.</p></div>`:'';
  return `<article class="answers">
  <p class="eyebrow">${safe(s.framework)} &nbsp; / &nbsp; ${names[state.condition]}</p>
  <h3>${safe(s.model)}</h3>
  <div class="outcome ${eq(v.expected,answer)?'yes':'no'}"><b>Trial ${t.trial} · ${eq(v.expected,answer)?'Pass':'Miss'}</b><span>${verdict(answer,v.expected)}</span></div>
  <div class="switch" role="group" aria-label="Highlight a trial">${s.trials.map(u=>`<button type="button" data-pick-trial="${u.trial}" aria-pressed="${u===t}">Trial ${u.trial}</button>`).join('')}</div>
  ${compareTable(rows,j,v)}
  ${note?`<p class="finding">${safe(note)}</p>`:''}${edit}
  <p class="detail">${variant[state.condition]} ${batch.correct} of the 15 jobs in this batch passed in trial ${t.trial}.</p>
  <a class="small-link" href="/?utm_source=trials&amp;utm_medium=referral&amp;utm_campaign=practice#desk">Grade your own reply →</a></article>`;
}
function pairedAnswer(j,v){
  const p=activePair(),reversed=p.direction==='lost';
  const error=p.decisions[reversed?3:0].value;
  const note=extra(j,v,error);
  const rows=p.decisions.map((d,i)=>answerRow(['Original A','Original B','Original C','Reversed'][i],d.value,v.expected,d.link,i===(state.list==='history'?0:3))).join('');
  const description=p.consistentAnswer?'The original prompt got the same answer all three times.':'Even the three identical original prompts did not always get the same grade.';
  const left=p.decisions[0].value,right=p.decisions[3].value;
  return `<article class="answers"><p class="eyebrow">${safe(p.route)} &nbsp; / &nbsp; ${p.effort==='thinking off'?'Thinking off':safe(p.effort||'Default')+' effort'}</p>
    <h3>${safe(p.name)}</h3><p class="identifier">${safe(p.model)}</p>
    <div class="outcome ${reversed?'no':'yes'}"><b>${reversed?'Pass → fail':'Fail → pass'}</b>
    <span>${left[2]!==right[2]?`Action changed from “${safe(left[2])}” to “${safe(right[2])}”`:`Action stayed “${safe(left[2])}”`}</span></div>
    ${compareTable(rows,j,v)}
    <p class="finding">${safe(description)} ${safe(note||verdict(error,v.expected)+'.')}</p>
    <p class="detail">A and reversed are the two scored sides here. B and C repeat the original prompt. The labels do not indicate which ran first.</p>
    <a class="small-link" href="${safe(p.decisions[state.list==='history'?0:3].link)}">Open this order on Workgrade ↗</a>
  </article>`;
}

function renderSelected(){
  const j=job(),v=j.versions[choice()];
  const entries=isTrial?jobs:filtered();
  const at=isTrial?jobs.indexOf(j):entries.indexOf(activePair());
  byId('case-number').textContent=isTrial?'Decision detail   /   '+names[state.condition]:'Decision detail   /   '+(activePair().direction==='lost'?'Pass to fail':'Fail to pass');
  byId('decision-label').textContent=j.short;
  byId('case-controls').innerHTML=optionsForCases();
  byId('readout').innerHTML=worksheet(j,v)+(isTrial?localAnswer(j,v):pairedAnswer(j,v));
  byId('readout').setAttribute('aria-busy','false');
  byId('position').textContent=(at+1)+' of '+entries.length;
  byId('stepper').hidden=false;
  byId('share').disabled=false;
  byId('share-status').textContent='';
}
const captions = {
  inspect27:'Inspect sent one message at a time. This setup got the correct action and record on every job. A number can still lose the point.',
  inspect4:'Each trial has 74 lowercase record codes and one omitted job. Each also gets 28 actions right. Only one decision per trial would pass if the code ignored letter case.',
  exgentic:'Exgentic requested one reply with no tools. The five withdrawn approvals account for the entire difference between the three trials.',
  nemo:'Terminus 2 wrote a file in NeMo Gym. The grader read the final file. An edit lost three correct decisions in trial 2 and gained one in trial 3.',
};
function renderTrial(){
  for(const el of all('[data-setup]'))pressed(el,el.dataset.setup===state.setup&&+el.dataset.trial===state.trial);
  const t=trial(),s=setup();
  byId('run-detail').textContent=s.framework+'   /   Trial '+state.trial;
  byId('run-name').textContent=s.model;
  byId('run-total').innerHTML=showCount(t.total,75);
  byId('run-notice').textContent=captions[s.key];
  const header=t.results.map(r=>`<th scope="col"><span class="wide">${names[r.condition]}</span><span class="narrow" title="${names[r.condition]}">${short[r.condition]}</span><span class="subtotal">${r.correct}/15</span></th>`).join('');
  const map=jobs.map(j=>{
    const marks=t.results.map(r=>{
      const name=r.condition, a=r.answers[j.skill], good=eq(a,j.versions[name].expected);
      const label=``.concat(j.short,', ',names[name],', ',good?'correct':a?'miss':'omitted');
      return `<td><button type="button" class="cell ${good?'ok':a?'miss':'empty'}" data-job="${j.skill}" data-condition="${name}" aria-pressed="${j.skill===state.job&&name===state.condition}" aria-label="${safe(label)}" title="${safe(label)}">${good?'✓':a?'×':'–'}</button></td>`;
    }).join('');
    return `<tr><th scope="row">${j.short}</th>${marks}</tr>`;
  }).join('');
  byId('map').innerHTML=`<table class="matrix"><caption class="sr">${safe(s.model)}, ${s.framework}, trial ${state.trial}. Select a decision for details.</caption><thead><tr><th scope="col">Order</th>${header}</tr></thead><tbody>${map}</tbody></table>`;
}
function renderChanges(){
  const entries=filtered();
  for(const el of all('[data-filter]'))pressed(el,el.dataset.filter===state.filter);
  byId('case-count').textContent=entries.length+' decisions shown';
  byId('case-list').innerHTML=entries.map(p=>{
    const lost=p.direction==='lost';
    return `<button type="button" class="case-button" data-case="${safe(p.key)}" aria-pressed="${p.key===state.case}">
     <span class="sign ${lost?'lost':'gained'}" aria-label="${lost?'Pass to fail':'Fail to pass'}">${lost?'−':'+ '}</span>
     <span class="case-name"><strong>${safe(jobById[p.skill].short)}</strong><span>${safe(p.name)}</span></span>
     <span class="case-arrow" aria-hidden="true">↘</span></button>`;
  }).join('');
}
function render(){
  if(isTrial)renderTrial();else renderChanges();
  renderSelected();
}
function goToDecision(){
  render();
  sync('#decision',true);
}
function step(delta){
  const entries=isTrial?jobs:filtered();
  const at=entries.indexOf(isTrial?job():activePair());
  const next=entries[(at+delta+entries.length)%entries.length];
  if(isTrial) state.job=next.skill;else state.case=next.key;
  goToDecision();
}
function shareFallback(url){
  const el=document.createElement('input');
  el.setAttribute('aria-label','Link to this decision');
  el.readOnly=true;
  el.value=url;
  byId('share-status').replaceChildren(el);
  el.focus();el.select();
}
function wire(){
  byId('case-controls').addEventListener('change',e=>{
    const id=e.target.id;
    const key={'order-select':'job','variant-select':'condition','setup-select':'setup','list-select':'list','pair-select':'case'}[id];
    if(!key)return;
    state[key]=e.target.value;
    render();
    sync('#decision');
    byId(id).focus({preventScroll:true});
  });
  byId('readout').addEventListener('click',e=>{
    const el=e.target.closest('[data-pick-trial]');
    if(!el)return;
    state.trial=+el.dataset.pickTrial;
    render();
    sync('#decision');
    document.querySelector('[data-pick-trial][aria-pressed=true]').focus({preventScroll:true});
  });
  byId('back-case').addEventListener('click',()=>step(-1));
  byId('next-case').addEventListener('click',()=>step(1));
  byId('results').addEventListener('click',e=>{
    const score=e.target.closest('[data-setup]');
    const cell=e.target.closest('[data-job]');
    const filter=e.target.closest('[data-filter]');
    const pair=e.target.closest('[data-case]');
    if(score){
      state.setup=score.dataset.setup;
      state.trial=+score.dataset.trial;
      render();
      sync('#results');
      if(document.querySelector('.focus-head').getBoundingClientRect().top>window.innerHeight-120)document.querySelector('.focus-panel').scrollIntoView({block:'start'});
    }else if(cell){
      state.job=cell.dataset.job;
      state.condition=cell.dataset.condition;
      goToDecision();
    }else if(filter){
      state.filter=filter.dataset.filter;
      state.case=filtered().some(p=>p.key===state.case)?state.case:filtered()[0].key;
      render();
      sync('#results');
    }else if(pair){
      state.case=pair.dataset.case;
      goToDecision();
    }
  });
  byId('share').addEventListener('click',async()=>{
    const url=caseUrl().href;
    try {
      await navigator.clipboard.writeText(url);
      byId('share-status').textContent='Link copied';
    } catch {shareFallback(url);}
  });
  addEventListener('popstate',()=>{
    init();render();
    if(location.hash==='#decision')byId('decision').scrollIntoView({block:'start'});
  });
}
async function start(){
  try{
    [data,jobs]=await Promise.all([get(isTrial?'./trials.json':'./changes.json'),get('/assets/jobs.json')]);
    jobById=Object.fromEntries(jobs.map(j=>[j.skill,j]));
    init();wire();render();
    if(location.hash==='#decision')byId('decision').scrollIntoView({block:'start'});
  }catch{
    const node=byId('readout');
    node.setAttribute('aria-busy','false');
    node.innerHTML='<p role="alert">The replies could not load. Use the CSV download above or reload the page.</p>';
    const notice=byId('run-name');
    if(notice)notice.textContent='The trial grid is unavailable.';
  }
}
start();
