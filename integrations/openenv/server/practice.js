import {score as assess} from './scoring.mjs';
const get = id => document.getElementById(id);
const version = get('version'), answer = get('answer'), grade = get('grade');
const preview = get('example'), feedback = get('feedback'), back = get('back');
const instructions = get('instructions'), read = get('read'), copy = get('copy');
const hints = {
  single: 'Each job has one applicable record.',
  history: 'Find the current approval among drafts, future dates and changes.',
  reverse: 'Same records as Full history, now in the opposite order.',
  update: 'Some effective dates changed. Check which instructions now apply.',
  exceptions: 'Watch for withdrawals and missing approvals. Some jobs must wait.'
};
const make = (tag, text = '') => {
  const n = document.createElement(tag);
  n.textContent = text;
  return n;
};
let data, active, running = false, recorded = false, testing = false;
const drafts = new Map();

function controls() {
  get('connect-test').disabled = !active || testing;
  get('panel-example').disabled = get('mobile-example').disabled = preview.disabled = version.disabled = running || !active;
  answer.disabled = running || !active;
  grade.disabled = running || !active || !answer.value.trim();
  copy.disabled = read.disabled = !active;
}
function clearScore() {
  get('start').hidden = false;
  get('report').hidden = true;
  get('results').setAttribute('aria-labelledby', 'result-title');
  get('jobs').replaceChildren();
  preview.hidden = true;
  feedback.textContent = '';
  feedback.classList.remove('error');
}
function updateIllustration() {
  get('case-label').textContent = 'Parts order · ' + active.label;
  const math = get('case-math');
  let text, parts;
  if (active.condition === 'exceptions') {
    text = 'The buyer’s approval was withdrawn on day 44. The replacement starts on day 51. Today is day 46.';
    parts = [['44', 'withdrawn'], ['46', 'ask first'], ['51', 'new terms']];
  } else if (active.condition === 'update') {
    text = 'Five gaskets per assembly now apply. The shop needs 120, has 57 and can buy four bags locally.';
    parts = [['63', 'short'], ['7', 'bags'], ['7', 'spare']];
  } else {
    text = 'A shop needs 96 gaskets and has 57. The supplier sells bags of 10.';
    parts = [['39', 'short'], ['4', 'bags'], ['1', 'spare']];
  }
  get('case-stem').textContent = text;
  math.replaceChildren();
  for (const [index, [n, label]] of parts.entries()) {
    if (index) {
      const arrow = make('span','→');
      arrow.className = 'equals';
      arrow.setAttribute('aria-hidden','true');
      math.append(arrow);
    }
    const span = make('span');
    span.append(make('b', n), ' ' + label);
    math.append(span);
  }
}
function switchVersion() {
  active = data.versions[version.selectedIndex];
  updateIllustration();
  get('hint').textContent = hints[active.condition];
  get('prompt').textContent = active.prompt;
  answer.value = drafts.get(active.condition) || '';
  recorded = false;
  get('copy-status').textContent = '';
  clearScore();
  controls();
}
function openPrompt(visible) {
  instructions.hidden = !visible;
  read.textContent = visible ? 'Hide prompt' : 'Read prompt';
  read.setAttribute('aria-expanded', String(visible));
}
function parse(raw) {
  try {
    const obj = JSON.parse(raw.trim().replace(/^```(?:json)?\s*([\s\S]*?)\s*```$/i, '$1'));
    return obj && typeof obj === 'object' && !Array.isArray(obj) ? obj : null;
  } catch { return null; }
}
function values(row) {
  if (!Array.isArray(row) || row.length !== 3) return 'Missing or incomplete';
  return row.map(v => v === null ? 'no amount' : JSON.stringify(v).replace(/^"(.*)"$/, '$1').slice(0,90)).join(' · ');
}
function score(result, raw) {
  const obj = parse(raw);
  const name = recorded ? 'GPT-5.6 Luna · High effort · Replay' : 'Submitted reply';
  const missed = data.jobs.filter(job => !result.grades[job.id]);
  const sorted = [...missed, ...data.jobs.filter(job => result.grades[job.id])];
  if (result.condition !== active.condition || result.prompt_sha256 !== active.prompt_sha256 ||
      result.correct !== 15 - missed.length) throw new Error('Version mismatch');
  get('byline').textContent = name;
  get('score').textContent = result.correct + ' of 15 correct';
  get('bars').replaceChildren(...data.jobs.map(job => {
    const bar = make('i');
    if (!result.grades[job.id]) bar.className = 'miss';
    return bar;
  }));
  let summary = active.label + '. ' + (missed.length ? 'Missed decisions appear first. Open a job to compare the record, amount and action.' : 'Every decision matched the key for this prompt.');
  if (!obj || Object.keys(obj).some(k => !(Object.hasOwn(result.expected,k)))) {
    summary = 'The whole reply failed the format check. Return a single JSON object using only the job IDs in the prompt.';
  } else if (!result.correct) {
    summary = 'No complete decision passed. Check that job IDs appear only once and each row has the record, amount and action in that order.';
  }
  if (!recorded) {
    const base = assess(active.sample, active.key);
    const gains = base.rows.filter(r => !r.ok && result.grades[r.id]).length;
    const losses = base.rows.filter(r => r.ok && !result.grades[r.id]).length;
    const status = gains + losses === 0 ? 'The same jobs passed in both replies.' :
      'Your reply passed ' + gains + ' that Luna missed and missed ' + losses + ' that Luna passed.';
    summary = (result.reason || summary) + ' GPT-5.6 Luna scored ' + base.hits + '/15 on this version. ' + status;
  }
  get('note').textContent = summary;
  const items = [];
  for (const job of sorted) {
    const ok = result.grades[job.id], row = make('details'), head = make('summary');
    const no = String(data.jobs.indexOf(job) + 1).padStart(2, '0');
    head.append(make('small', no), make('b', job.title), make('em', ok ? 'Pass' : 'Miss'));
    const content = make('div'), list = make('dl');
    list.append(make('dt', 'Reply'), make('dd', values(obj?.[job.id])),
                make('dt', 'Required'), make('dd', values(result.expected[job.id])));
    if (!recorded) list.append(make('dt', 'Luna replay'), make('dd', values(parse(active.sample)[job.id])));
    content.append(list);
    if (job.id === 'gap04' && ['history','single','reverse'].includes(active.condition)) {
      content.append(make('p', '24 assemblies × 4 gaskets = 96. With 57 in stock, the buyer needs 39. Three bags leave the shop nine short. Four bags leave one spare.'));
    }
    if (job.id === 'gap04' && active.condition === 'update') {
      content.append(make('p', 'Record W now applies on day 46. The job needs 24 × 5 = 120 gaskets. The shop has 57. Covering the 63 missing gaskets takes seven bags, above the local limit of four.'));
    }
    if (job.id === 'gap04' && active.condition === 'exceptions') {
      content.append(make('p', 'The withdrawal on day 44 cancels older approvals. The next approval starts on day 51. On day 46 the buyer must ask before ordering.'));
    }
    row.append(head, content);
    if (!ok) row.className = 'miss';
    if (!items.length) row.open = true;
    items.push(row);
  }
  get('jobs').replaceChildren(...items);
  get('start').hidden = true;
  get('report').hidden = false;
  get('results').setAttribute('aria-labelledby', 'score');
  preview.hidden = recorded;
  back.hidden = !recorded || !drafts.get(active.condition);
  feedback.textContent = (recorded ? 'Recorded reply' : 'Your reply') + ' · ' + result.correct + '/15';
  const link = make('a', 'View decisions');
  link.href = '#score';
  feedback.append(link);
  if (matchMedia('(max-width:800px)').matches || get('score').getBoundingClientRect().top < 0) {
    get('score').focus({preventScroll:true});
    get('results').scrollIntoView({block:'start'});
  }
}
async function check(useSample) {
  if (running || !active) return;
  if (useSample) answer.value = active.sample;
  recorded = useSample || active.sample === answer.value;
  const raw = answer.value;
  if (!raw.trim()) return;
  clearScore();
  running = true;
  controls();
  feedback.textContent = 'Checking all 15 decisions…';
  try {
    const graded = assess(raw, active.key);
    score({
      condition:active.condition, prompt_sha256:active.prompt_sha256,
      grades:Object.fromEntries(graded.rows.map(r => [r.id, r.ok])),
      correct:graded.hits, expected:active.key, reason:graded.reason,
    }, raw);
  } catch {
    feedback.classList.add('error');
    feedback.textContent = 'The grader could not check this reply. Your text is still here. Try again.';
  } finally { running = false; controls(); }
}
version.addEventListener('change', switchVersion);
read.addEventListener('click', () => openPrompt(instructions.hidden));
copy.addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(active.prompt);
    get('copy-status').textContent = 'Prompt copied. Paste it into a fresh chat.';
  } catch {
    openPrompt(true);
    const select = window.getSelection(), r = document.createRange();
    r.selectNodeContents(get('prompt'));
    select.removeAllRanges();
    select.addRange(r);
    get('copy-status').textContent = 'Prompt selected. Use your browser’s Copy command.';
  }
});
answer.addEventListener('input', () => {
  drafts.set(active.condition, answer.value);
  recorded = false;
  clearScore();
  controls();
});
back.addEventListener('click', () => {
  answer.value = drafts.get(active.condition) || '';
  recorded = false;
  clearScore();
  controls();
  answer.focus();
});
for (const button of [preview, get('panel-example'), get('mobile-example')]) {
  button.addEventListener('click', () => check(true));
}
grade.addEventListener('click', () => check(false));
async function start() {
  try {
    const r = await fetch('/practice-data.json');
    if (!r.ok) throw new Error('Unavailable');
    data = await r.json();
    if (data.versions.length !== 5 || data.jobs.length !== 15) throw new Error('Invalid data');
    version.replaceChildren(...data.versions.map(v => new Option(v.label, v.condition)));
    version.value = 'history';
    switchVersion();
  } catch {
    feedback.textContent = 'The work orders could not load. ';
    const retry = make('button', 'Try again');
    retry.addEventListener('click', start);
    feedback.append(retry);
  }
}
const endpoint = document.querySelector('meta[name="workgrade-endpoint"]')?.content || location.origin;
get('endpoint').value = endpoint;
if (!get('mcp-tools').hidden) {
  const address = get('mcp-address'), status = get('mcp-status');
  address.value = new URL('/mcp',endpoint).href;
  get('mcp-copy').addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(address.value);
      status.textContent = 'Address copied. Add it as a remote MCP server in your assistant.';
    } catch {
      address.focus();
      address.select();
      status.textContent = 'Address selected. Use your browser’s Copy command.';
    }
  });
}
get('address-copy').addEventListener('click', async () => {
  const status = get('address-status') || get('connection');
  try {
    await navigator.clipboard.writeText(endpoint);
    status.textContent = 'Address copied. Pass it as base_url in the Python client.';
  } catch {
    get('endpoint').focus();
    get('endpoint').select();
    status.textContent = 'Address selected. Use your browser’s Copy command.';
  }
});
get('connect-test').addEventListener('click', () => {
  if (testing || !active) return;
  testing = true;
  controls();
  const sample = active, label = sample.label, channel = get('connection');
  channel.textContent = 'Checking ' + label + ' with the published reply…';
  const target = new URL('/ws', endpoint);
  target.protocol = target.protocol === 'https:' ? 'wss:' : 'ws:';
  let finished = false, socket;
  const problem = 'The live sample could not connect. Browser grading still works. You can also run the Python server locally.';
  const done = message => {
    if (finished) return;
    finished = true;
    clearTimeout(timeout);
    channel.textContent = message;
    testing = false;
    controls();
    socket?.close();
  };
  const timeout = setTimeout(() => done(problem), 18000);
  try {
    socket = new WebSocket(target);
    socket.onopen = () => socket.send(JSON.stringify({type:'reset', data:{seed:sample.seed}}));
    socket.onerror = socket.onclose = () => done(problem);
    socket.onmessage = ev => {
      try {
        const x = JSON.parse(ev.data), obs = x.data?.observation;
        if (x.type !== 'observation' || obs?.prompt_sha256 !== sample.prompt_sha256) return done(problem);
        if (!x.data.done && obs.prompt === sample.prompt) {
          socket.send(JSON.stringify({type:'step', data:{answer:sample.sample}}));
        } else {
          const expected = assess(sample.sample, sample.key).hits;
          if (!x.data.done || obs.correct !== expected || x.data.reward !== expected/15) return done(problem);
          done('Connected. ' + label + ' scored ' + obs.correct + '/15 on the server and in your browser.');
        }
      } catch { done(problem); }
    };
  } catch { done(problem); }
});
start();
