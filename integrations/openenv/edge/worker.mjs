// Cloudflare Pages entry point. Browser grading uses only static assets.
import {serveMcp} from './mcp.mjs';
import { session, results } from './session.mjs';
import { practice, metadata, schema } from './catalog.mjs';

const {versions} = practice;
const publicInputs = {
  jobs:practice.jobs,
  versions:versions.map(({key, ...rest}) => rest),
};
const json = (body, status=200) => Response.json(body, {
  status, headers:{'cache-control':'no-store','access-control-allow-origin':'*'}
});
export default {
  async fetch(request, env) {
    const path = new URL(request.url).pathname;
    if (path === '/mcp') return serveMcp(request);
    if (path === '/ws') {
      if (request.headers.get('Upgrade')?.toLowerCase() !== 'websocket') {
        return new Response('OpenEnv clients connect here using WebSocket.',{status:426});
      }
      const pair = new WebSocketPair(), [client,server]=Object.values(pair);
      const dispatch = session(versions);
      server.accept();
      server.addEventListener('message', event => {
        let msg;
        try { msg=JSON.parse(event.data); } catch {
          server.send(JSON.stringify({type:'error', data:{code:'INVALID_JSON', message:'Expected a JSON message.'}}));
          return;
        }
        const out = dispatch(msg);
        if (out === null) { server.close(1000,'Episode closed'); return; }
        server.send(JSON.stringify(out));
      });
      server.addEventListener('close',()=>{ if (server.readyState === 2) server.close(1000); });
      return new Response(null,{status:101,webSocket:client});
    }
    if (request.method === 'GET') {
      if (path === '/health') return json({status:'healthy'});
      if (path === '/metadata') return json(metadata);
      if (path === '/schema') return json(schema);
      if (path === '/orders') return json(publicInputs);
      if (path === '/list_environments') return json([metadata.name]);
    }
    if (path === '/grade' && request.method === 'POST') {
      let entry;
      try { entry=await request.json(); } catch { return json({detail:'Expected JSON.'},400); }
      if (typeof entry?.answer !== 'string') return json({detail:'Expected answer as text.'},422);
      const row=versions.find(v=>v.condition===entry.condition&&v.prompt_sha256===entry.prompt_sha256);
      if (!row) return json({detail:'Choose the same version as your reply.'},409);
      return json({...results(row,entry.answer),expected:row.key});
    }
    return env.ASSETS.fetch(request);
  },
};
