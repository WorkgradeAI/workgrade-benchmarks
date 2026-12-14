// Stateless MCP server. The Grader uses the exact WebSocket scoring function.
import {createMcpHandler, McpServer, originValidationResponse} from '@modelcontextprotocol/server';
import {z} from 'zod';
import {practice} from './catalog.mjs';
import {results} from './session.mjs';
import {link, lookup, studies} from './results.mjs';

const response = data => ({
  content:[{type:'text',text:JSON.stringify(data)}],
  ...(data.error ? {isError:true} : {structuredContent:data}),
});
const read = {readOnlyHint:true, destructiveHint:false, idempotentHint:true, openWorldHint:false};
const version = z.enum(['single','history','reverse','update','exceptions']);
const handler=createMcpHandler(()=>{
  const server = new McpServer({name:'workgrade-benchmarks',title:'Workgrade Benchmarks',
    version:'1.0.0',websiteUrl:'https://workgrade.org/'});
  server.registerTool('workgrade_results',{
    title:'Look up Workgrade results',
    description:'List public models and studies, or return one model’s measured scores and a link to the evidence. Each row keeps its own denominator, setting, effort and pass status when applicable. No model runs or sign-in.',
    annotations:{...read,openWorldHint:true},
    inputSchema:z.strictObject({
      model:z.string().trim().min(1).max(180).optional().describe('One ID or full name. Omit to list published models.'),
      study:z.enum(Object.keys(studies)).optional().describe('Optional study filter. Only released measurements appear.'),
      offset:z.number().int().nonnegative().optional().describe('For a model, use next_offset to fetch the next 20 results.')
    })
  }, async args=>{
    try {return response(await lookup(args));}
    catch {return response({error:'Could not read the current public scores. Try the source page.',results:link()});}
  });
  server.registerTool('workgrade_prompt',{
    title:'Get a practice prompt',
    description:'Read one Workgrade exercise covering 15 simulated work orders. Use the prompt unedited in a fresh model conversation without tools. Save the condition and SHA-256 for workgrade_grade. Contains no key or example reply.',
    annotations:read,
    inputSchema:z.strictObject({condition:version.optional().describe('Defaults to history. Each condition uses the same jobs with different records.')})
  }, async ({condition='history'})=>{
    const row=practice.versions.find(v=>v.condition===condition);
    return response({condition,label:row.label,prompt_sha256:row.prompt_sha256,prompt:row.prompt});
  });
  server.registerTool('workgrade_grade',{
    title:'Grade a practice reply',
    description:'Score the unedited JSON reply to one public Workgrade practice prompt. Each of the 15 decisions needs the right record, amount and action. Use synthetic exercise replies only. Nothing is submitted to a leaderboard.',
    annotations:read,
    inputSchema:z.strictObject({
      condition:version, prompt_sha256:z.string().regex(/^[a-f0-9]{64}$/).describe('Hash supplied by workgrade_prompt for this condition.'),
      answer:z.string().max(131072).describe('Original reply as text, including its JSON punctuation. Use only public practice material.')
    })
  }, async ({condition,prompt_sha256,answer})=>{
    const row=practice.versions.find(v=>v.condition===condition && v.prompt_sha256===prompt_sha256);
    if (!row) return response({error:'That hash and condition refer to different prompts. Use the pair returned by workgrade_prompt.'});
    const grade=results(row,answer);
    const missed=Object.keys(grade.grades).filter(k=>!grade.grades[k]);
    return response({...grade, missed, results:link('records'),
      meaning:'One point for each complete decision. Reward is the fraction correct. This is a public practice score.'});
  });
  return server;
});

// The native OpenEnv API uses HTTP 200 for JSON-RPC errors on its plain
// JSON endpoint. Preserve that contract for plain JSON callers. Negotiated
// Streamable HTTP clients receive the SDK status and body without changes.
export async function serveMcp(request) {
  const host=new URL(request.url).hostname;
  const rejected=originValidationResponse(request, [host,'workgrade.org','www.workgrade.org',
    'openenv.workgrade.org','cryptojim-workgrade-orders.static.hf.space']);
  if (rejected) return rejected;
  const result=await handler.fetch(request);
  if (result.status===400 && request.method==='POST' &&
      !request.headers.has('MCP-Protocol-Version') &&
      !/text\/event-stream/i.test(request.headers.get('accept')||'') &&
      /application\/json/i.test(result.headers.get('content-type')||'')) {
    const error=await result.clone().json().catch(()=>null);
    if (error?.jsonrpc==='2.0' && [-32600,-32700].includes(error.error?.code)) {
      return Response.json(error,{headers:{'cache-control':'no-store'}});
    }
  }
  return result;
}
