// Workgrade · changing instructions. Pure scoring, with no browser or network dependencies.
function duplicateField(text) {
  // JSON.parse already validated syntax. Walk JSON strings and object boundaries
  // before accepting its last-value-wins interpretation of any repeated key.
  const stack = [];
  for (const token of text.matchAll(/"[^"\\]*(?:\\.[^"\\]*)*"(\s*:)?|[{}]/g)) {
    if (token[0] === '{') stack.push(new Set());
    else if (token[0] === '}') stack.pop();
    else if (token[1]) {
      const field = JSON.parse(token[0].slice(0, -token[1].length));
      const keys = stack[stack.length - 1];
      if (keys.has(field)) return true;
      keys.add(field);
    }
  }
  return false;
}

function readReply(input, key) {
  let text = input.trim();
  if (!text) return {reason:'No reply yet. Paste a model reply or try the recorded example.'};
  const fence = /^```(?:json)?\s*([\s\S]*?)\s*```$/i.exec(text);
  if (fence) text = fence[1];
  let item;
  try { item = JSON.parse(text); }
  catch { return {reason:'The reply must be valid JSON. Remove any surrounding commentary and check the punctuation.'}; }
  if (!item || typeof item !== 'object' || Array.isArray(item)) {
    return {reason:'The reply must be one JSON object containing the work orders.'};
  }
  if (duplicateField(text)) return {reason:'The reply repeats a key. A repeated key invalidates the full batch.'};
  if (Object.keys(item).some(k=>!Object.hasOwn(key,k))) {
    return {reason:'The reply contains an extra work order or field. Extra keys invalidate the full batch.'};
  }
  return {item};
}

export function score(input,key) {
  const {item,reason} = readReply(input,key);
  const rows = Object.entries(key).map(([id,expected])=>{
    const present = item && Object.hasOwn(item,id);
    const answer = present ? item[id] : undefined;
    const valid = Array.isArray(answer) && answer.length === 3 &&
      typeof answer[0] === 'string' && typeof answer[2] === 'string' &&
      (answer[1] === null || Number.isSafeInteger(answer[1]));
    const differences = valid ? ['record','amount','action'].filter((_,i)=>answer[i]!==expected[i]) : [];
    const ok = valid && !differences.length;
    const problem = reason ? 'Invalid batch' : !present ? 'Missing' : !valid ? 'Wrong format' : differences.join(' + ');
    return {id,ok,expected,answer,problem:ok?'':problem};
  });
  return {hits:rows.filter(r=>r.ok).length,rows,reason};
}
