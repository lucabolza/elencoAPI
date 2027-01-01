"""Publish only the immutable read-only REST/MCP preview using a scoped token.
No DNS, paid products, third-party provider calls or secret output.
"""
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
ACCOUNT = "4594ed7e03d4efc329a323c2692dd8f5"
SCRIPT = "ronzapi"
BASE = "https://ronzapi.lukabolza.workers.dev"
TOKEN = os.environ.get("RONZAPI_CF_TOKEN")
if not TOKEN:
    sys.exit("Missing RONZAPI_CF_TOKEN (scoped Workers Scripts write token)")
site = Path(sys.argv[1] if len(sys.argv)>1 else "_sito").resolve()
subprocess.run([sys.executable,str(ROOT/"prepare.py"),str(site)],check=True)
modules = {
    "preview.mjs": (ROOT/"preview.mjs").read_bytes(),
    "playground.mjs": (ROOT/"playground.mjs").read_bytes(),
    "worker.mjs": (ROOT/"worker.mjs").read_text().replace('"../motore.js"','"./motore.mjs"').replace('"../taxonomy.mjs"','"./taxonomy.mjs"').encode(),
    "taxonomy.mjs": (ROOT.parent/"taxonomy.mjs").read_bytes(),
    "motore.mjs": (ROOT.parent/"motore.js").read_text().replace("if (typeof module != 'undefined') module.exports = creaMotore;","export default creaMotore;").encode(),
    **{f"generated-{name}.mjs": (ROOT/f"generated-{name}.mjs").read_bytes() for name in ("catalog","index")},
}
boundary = "ronzapi-"+uuid4().hex
parts = []
def part(name,body,mime,filename=None):
    dispose=f'Content-Disposition: form-data; name="{name}"'+(f'; filename="{filename}"' if filename else "")
    parts.extend([f"--{boundary}\r\n{dispose}\r\nContent-Type: {mime}\r\n\r\n".encode(),body,b"\r\n"])
part("metadata",json.dumps({"main_module":"preview.mjs","bindings":[],"compatibility_date":"2026-12-01"}).encode(),"application/json")
for name,body in modules.items():
    part(name,body,"application/javascript+module",name)
parts.append(f"--{boundary}--\r\n".encode())
req=urllib.request.Request(f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT}/workers/scripts/{SCRIPT}",data=b"".join(parts),headers={"Authorization":"Bearer "+TOKEN,"Content-Type":f"multipart/form-data; boundary={boundary}"},method="PUT")
with urllib.request.urlopen(req,timeout=90) as r:
    result=json.load(r)
if not result.get("success"):
    sys.exit("Cloudflare rejected deployment")
print("Worker bundle uploaded; deployment:",result.get("result",{}).get("deployment_id"))
# Smoke test; immutable snapshot must match exactly. No provider calls.
with urllib.request.urlopen(BASE+"/api/v1/stats",timeout=30) as r:
    live=json.load(r)
expected=json.loads((site/"api/v1/index.json").read_text())
if (live["count"],live["snapshot"])!=(expected["count"],expected["snapshot"]):
    sys.exit("Preview snapshot mismatch")
with urllib.request.urlopen(BASE+"/api/v1/search?q=meteo&limit=1",timeout=20) as r:
    assert json.load(r)["items"],"No search results"
rpc={"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}
request=urllib.request.Request(BASE+"/mcp",data=json.dumps(rpc).encode(),headers={"Content-Type":"application/json","Accept":"application/json, text/event-stream","MCP-Protocol-Version":"2025-11-25"})
with urllib.request.urlopen(request,timeout=20) as r:
    assert any(t["name"]=="search_apis" for t in json.load(r)["result"]["tools"])
print("Smoke tests passed")
