"""Build a public OpenEnv endpoint and a second copy of the browser exercise."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
from urllib.parse import urlsplit
from fastapi.testclient import TestClient

HERE = Path(__file__).resolve().parent
bundle, dest = (Path(arg).resolve() for arg in sys.argv[1:3])
endpoint = sys.argv[3].rstrip("/")
if urlsplit(endpoint).scheme not in ("http", "https") or not urlsplit(endpoint).netloc:
    raise ValueError("Supply a server URL.")
sys.path.insert(0, str(bundle.parent))
from workgrade_orders.server.app import app


def dumps(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


with TestClient(app) as client:
    practice = client.get("/practice-data.json").json()
    metadata = client.get("/metadata").json()
    schema = client.get("/schema").json()
    api = client.get("/openapi.json").json()
    assert [v["seed"] for v in practice["versions"]] == [0, 1, 2, 3, 4]
    assert all(len(v["key"]) == 15 for v in practice["versions"])

# OpenEnv production mode uses WebSocket for reset, step and state. Retain
# the FastAPI routes available over HTTP and the components they reference.
paths = ["/orders", "/grade", "/metadata", "/health", "/schema", "/list_environments"]
api["paths"] = {path: api["paths"][path] for path in paths}
api["info"] = dict(title="Workgrade public practice", version="1.0.0",
    description="Changing instructions. Connect to /ws with an OpenEnv client to reset, step and read state. The HTTP grader is independent of those sessions.",
    contact=dict(name="Workgrade Benchmarks by Utlyze", url="https://workgrade.org/"))
api["servers"] = [{"url":endpoint}]
api.pop("tags",None)
api["paths"]["/grade"]["post"]["responses"].update({
    "409":{"description":"The prompt hash and condition do not match."},
    "400":{"description":"Expected a JSON request."},
})
api["paths"]["/mcp"] = {"post":{
    "operationId":"workgradeMcp", "summary":"Access Workgrade tools using MCP Streamable HTTP",
    "description":"Use an MCP client. The server provides workgrade_results, workgrade_prompt and workgrade_grade.",
    "requestBody":{"required":True,"content":{"application/json":{"schema":{"type":"object"}}}},
    "responses":{"200":{"description":"MCP result or JSON-RPC error"},
                 "202":{"description":"Notification accepted"},
                 "400":{"description":"Invalid MCP request"},
                 "403":{"description":"Invalid Origin header"},
                 "415":{"description":"Expected JSON"}}}}
all_types = api["components"]["schemas"]
components = {}
while True:
    data = dumps([api["paths"],components])
    added = {k:v for k,v in all_types.items()
             if k not in components and f'#/components/schemas/{k}"' in data}
    if not added:
        break
    components.update(added)
api["components"]={"schemas":components}

for prefix in ("pages", "static"):
    out = dest / prefix
    (out / "assets").mkdir(parents=True, exist_ok=False)
    source = bundle / "server"
    for name in ("practice.js", "scoring.mjs", "site.css", "workgrade.svg"):
        shutil.copyfile(source / name, out / "assets" / name)
    (out / "practice-data.json").write_text(dumps(practice) + "\n")
    html = (source / "index.html").read_text()
    if prefix == "static":
        html = html.replace("<head>", f'<head>\n<meta name="workgrade-endpoint" content="{endpoint}">')
        html = html.replace('href="/schema"', f'href="{endpoint}/schema"')
    html = html.replace("<head>", f'<head>\n<link rel="canonical" href="{endpoint}/">')
    html = html.replace('id="mcp-tools" hidden','id="mcp-tools"')
    html = html.replace('id="mcp-jump" hidden','id="mcp-jump"')
    html = html.replace('href="#connect">OpenEnv</a>', 'href="#connect">Connect</a>')
    html = html.replace('href="/openapi.json"', f'href="{endpoint}/openapi.json"')
    html = html.replace('href="/notices.txt"', f'href="{endpoint}/notices.txt"')
    (out / "index.html").write_text(html)

pages = dest / "pages"
(pages / "openapi.json").write_text(dumps(api) + "\n")
# Only the programmatic interfaces use a Function. Everything else is static.
(pages / "_routes.json").write_text(dumps({
    "version":1,
    "include":["/ws","/mcp",*paths],
    "exclude":[],
}) + "\n")
(pages / "_headers").write_text(
    "/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n"
    "  Permissions-Policy: camera=(), microphone=(), geolocation=()\n"
    "  Content-Security-Policy: default-src 'self'; connect-src 'self' wss: ws:; object-src 'none'; base-uri 'none'; form-action 'none'\n"
    "/openapi.json\n  Access-Control-Allow-Origin: *\n"
)
(pages / "robots.txt").write_text("User-agent: *\nAllow: /\n")
worker = dest / "worker"
worker.mkdir()
shutil.copyfile(HERE / "worker.mjs", worker / "index.mjs")
shutil.copyfile(HERE / "session.mjs", worker / "session.mjs")
shutil.copyfile(bundle / "server/scoring.mjs", worker / "scoring.mjs")
(worker / "catalog.mjs").write_text(
    f"export const practice = {dumps(practice)};\n"
    f"export const metadata = {dumps(metadata)};\n"
    f"export const schema = {dumps(schema)};\n"
)

# Keep npm dependencies outside both asset folders. Wrangler loads the worker
# from source and bundles the pinned SDK for the target runtime on deployment.
(pages / "_worker.js").write_text("export {default} from '../worker/index.mjs';\n")
for name in ("mcp.mjs", "results.mjs", "package.json", "package-lock.json"):
    shutil.copyfile(HERE / name,worker / name)
subprocess.run(["npm","ci","--ignore-scripts","--no-fund","--no-audit"],cwd=worker,check=True)
licenses=[(bundle / "LICENSE").read_text()]
lock=json.loads((worker / "package-lock.json").read_text())["packages"]
for folder, meta in lock.items():
    if folder:
        licenses.append(folder.removeprefix("node_modules/")+" "+meta["version"])
        for name in ("LICENSE","NOTICE"):
            notice=worker/folder/name
            if name=="LICENSE" or notice.exists():
                licenses.append(notice.read_text())
(pages / "notices.txt").write_text("\n\n".join(licenses))
print("Browser exercise, OpenEnv and MCP built with the same public records.")
