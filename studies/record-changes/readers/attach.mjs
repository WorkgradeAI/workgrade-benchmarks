// Add the readers and their discovery links to an already built practice site.
import {strict as assert} from 'node:assert';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {join,resolve} from 'node:path';
import {copyFileSync,readFileSync,writeFileSync} from 'node:fs';

assert.equal(process.argv.length,4,'Supply the practice site folder and the Inspect v1.0.0 checkout');
const path=resolve(process.argv[2]);
const root=resolve(fileURLToPath(new URL('../../../',import.meta.url)));
const home=join(path,'index.html');
const html=readFileSync(home,'utf8');
assert(html.includes('id="desk"') && html.includes('id="mcp-tools"'));
const canonical=html.match(/rel="canonical" href="([^"]+)"/)?.[1];
assert(canonical);
const base=new URL(canonical);
assert.equal(base.pathname,'/');
const build=join(root,'studies/record-changes/readers/build.mjs');
execFileSync(process.execPath,['--require',join(root,'harness/deny-network.cjs'),build,path,process.argv[3]],{stdio:'inherit'});

const intro='and the right next step.';
const links='<span class="case-links"><a href="/runs/">Explore 12 model trials</a><a href="/changes/">Trace 23 changed decisions</a></span>';
assert(html.includes(intro));
if(!html.includes('class="case-links"')){
  writeFileSync(home,html.replace(intro,intro+'\n'+links));
}
const css=join(path,'assets/site.css');
const style=readFileSync(css,'utf8');
if(!style.includes('.case-links'))writeFileSync(css,style.trimEnd()+`
.case-links{display:flex;gap:.2rem 1.45rem;flex-wrap:wrap;margin-top:.69rem}
.case-links a{font-weight:620;font-size:.95rem;display:inline-flex;align-items:center;min-height:2.25rem}
@media(max-width:640px){.case-links{gap:.15rem 1.1rem}.case-links a{font-size:.91rem}}
`);
copyFileSync(new URL('./llms.txt',import.meta.url),join(path,'llms.txt'));
const navigation=['','runs/','changes/'].map(route=>'  <url><loc>'+new URL(route,base).href+'</loc></url>').join('\n');
writeFileSync(join(path,'sitemap.xml'),'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+navigation+'\n</urlset>\n');
writeFileSync(join(path,'robots.txt'),'User-agent: *\nAllow: /\nSitemap: '+new URL('sitemap.xml',base).href+'\n');
