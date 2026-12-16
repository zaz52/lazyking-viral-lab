#!/usr/bin/env python3
"""Deploy viral-topic-distill workbench to Cloudflare Worker, bind topic.lyyhome.cv.

Source: github.com/lonely-dance-lab/viral-topic-distill (MIT).
Static assets are embedded in the worker; /api/* forwards to api.monid.ai
with the owner's Monid key from the MONID_KEY worker secret (set via the
Cloudflare secrets API, never in this repo, never shown in the UI).
Public site (owner decision 2026-12-16): anyone can use it, so /api/start
is allowlisted to exactly the provider+endpoint pairs the page uses,
same-origin only, per-IP rate limited; balance endpoint is not exposed.
Author's Cloudflare Web Analytics line was removed from index.html per README.
"""
import base64, json, os, sys, urllib.request, urllib.error
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

ACCOUNT = "8595c61366aaaa5554add9bc3d8174d9"
ZONE = "9c393fb52932b27c5371b2f35e7171ed"
HOSTNAME = "topic.lyyhome.cv"
SCRIPT = "viral-topic-workbench"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, "app", "public")

html = open(os.path.join(PUB, "index.html"), encoding="utf-8").read()
sample = open(os.path.join(PUB, "sample.json"), encoding="utf-8").read()
og_b64 = base64.b64encode(open(os.path.join(PUB, "og.png"), "rb").read()).decode()
assert "cloudflareinsights" not in html, "analytics line must be removed before deploy"
assert "X-Monid-Key" not in html and "Monid API Key" not in html, "key UI must stay removed"

# Embed the same handler used by Wrangler, including the live price check.
handler = open(os.path.join(ROOT, "app", "worker.js"), encoding="utf-8").read()
asset_line = "if (!url.pathname.startsWith('/api/')) return env.ASSETS.fetch(req);"
assert handler.count(asset_line) == 1
assets = r"""
  if(url.pathname==='/'||url.pathname==='/index.html')
    return new Response(HTML,{headers:{'content-type':'text/html; charset=utf-8','cache-control':'public, max-age=60','x-content-type-options':'nosniff'}});
  if(url.pathname==='/sample.json')
    return new Response(SAMPLE,{headers:{'content-type':'application/json; charset=utf-8','cache-control':'public, max-age=3600'}});
  if(url.pathname==='/og.png'){
    const bin=atob(OG_B64); const bytes=new Uint8Array(bin.length);
    for(let i=0;i<bin.length;i++)bytes[i]=bin.charCodeAt(i);
    return new Response(bytes,{headers:{'content-type':'image/png','cache-control':'public, max-age=86400'}});
  }
  if(!url.pathname.startsWith('/api/')) return new Response('404 Not Found',{status:404});
"""
WORKER = (
    "const HTML=" + json.dumps(html, ensure_ascii=False) + ";\n"
    "const SAMPLE=" + json.dumps(sample, ensure_ascii=False) + ";\n"
    "const OG_B64=" + json.dumps(og_b64) + ";\n"
    + handler.replace(asset_line, assets)
)


def call(method, path, data=None, ct="application/json"):
    req = urllib.request.Request("https://api.cloudflare.com/client/v4" + path, data=data, method=method)
    if data:
        req.add_header("Content-Type", ct)
    add_surrogate_to_request(req, "custom.cloudflare", allowed_hosts=["api.cloudflare.com"])
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return read_json_response(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{method} {path} -> HTTP {e.code}: {e.read().decode('utf-8','replace')[:1500]}")


existing = call("GET", f"/accounts/{ACCOUNT}/workers/domains")
mine = [d for d in (existing.get("result") or []) if d.get("hostname") == HOSTNAME]
print("existing binding:", mine)
if mine and mine[0].get("service") != SCRIPT:
    raise SystemExit(f"{HOSTNAME} already bound to {mine[0].get('service')}, stop")

boundary = "----viraltopic9c1e"
metadata = {"main_module": "worker.js", "compatibility_date": "2025-06-04", "bindings": [], "keep_bindings": ["secret_text"]}
body = (
    f"--{boundary}\r\nContent-Disposition: form-data; name=\"metadata\"\r\nContent-Type: application/json\r\n\r\n".encode()
    + json.dumps(metadata).encode() + b"\r\n"
    + f"--{boundary}\r\nContent-Disposition: form-data; name=\"worker.js\"; filename=\"worker.js\"\r\nContent-Type: application/javascript+module\r\n\r\n".encode()
    + WORKER.encode() + f"\r\n--{boundary}--\r\n".encode()
)
r = call("PUT", f"/accounts/{ACCOUNT}/workers/scripts/{SCRIPT}", body,
         f"multipart/form-data; boundary={boundary}")
print("worker upload:", r.get("success"), (r.get("result") or {}).get("id"), "worker bytes:", len(WORKER.encode()))
if mine:
    print("already bound")
    sys.exit(0)
r = call("PUT", f"/accounts/{ACCOUNT}/workers/domains",
         json.dumps({"zone_id": ZONE, "hostname": HOSTNAME, "service": SCRIPT,
                     "environment": "production"}).encode())
print("domain bind:", r.get("success"), json.dumps(r.get("result"))[:400])
