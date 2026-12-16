"""爆款选题工作台 · 本地服务（不想部署到 Cloudflare 时用）

Monid 的接口不允许网页直接跨域调用，这个小服务在你自己电脑上帮网页转发请求，
接口和 worker.js 完全一样。不需要安装任何依赖：

    python3 server.py

然后浏览器打开 http://127.0.0.1:8765

Key 只在你的浏览器和这台电脑之间传递，再由这里转发给 api.monid.ai，不会写进日志或文件。
"""
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

API = 'https://api.monid.ai'
HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get('PORT', '8765'))


def forward(method, path, key, body=None, timeout=150):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method, headers={
        'Authorization': f'Bearer {key}', 'Content-Type': 'application/json',
        'User-Agent': 'viral-topic-workbench/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=os.path.join(HERE, 'public'), **kw)

    def log_message(self, fmt, *args):  # 不打印请求，避免把参数写进终端
        pass

    def reply(self, code, raw):
        if not isinstance(raw, (bytes, bytearray)):
            raw = json.dumps(raw, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def guard(self):
        origin = self.headers.get('Origin') or ''
        if origin and urllib.parse.urlparse(origin).hostname not in ('127.0.0.1', 'localhost'):
            self.reply(403, {'error': 'forbidden'})
            return None
        k = (self.headers.get('X-Monid-Key') or '').strip()
        if not k or len(k) > 400:
            self.reply(400, {'error': '缺少 Key'})
            return None
        return k

    def do_GET(self):
        p = urllib.parse.urlparse(self.path)
        if not p.path.startswith('/api/'):
            return super().do_GET()
        k = self.guard()
        if not k:
            return
        m = re.fullmatch(r'/api/runs/([A-Za-z0-9_-]{6,64})', p.path)
        if m:
            return self.reply(*forward('GET', f'/v1/runs/{m.group(1)}', k))
        if p.path == '/api/balance':
            return self.reply(*forward('GET', '/v1/wallet/balance', k))
        if p.path == '/api/file':
            u = urllib.parse.parse_qs(p.query).get('u', [''])[0]
            pu = urllib.parse.urlparse(u)
            h = pu.hostname or ''
            if pu.scheme != 'https' or not (h == 'sfs.monid.ai' or (h.startswith('sfs.') and h.endswith('.monid.ai'))):
                return self.reply(403, {'error': 'forbidden'})
            with urllib.request.urlopen(u, timeout=120) as r:
                return self.reply(r.status, r.read())
        return self.reply(404, {'error': 'not found'})

    def do_POST(self):
        if self.path != '/api/start':
            return self.reply(404, {'error': 'not found'})
        k = self.guard()
        if not k:
            return
        try:
            n = int(self.headers.get('Content-Length') or 0)
            b = json.loads(self.rfile.read(min(n, 200_000)) or b'{}')
            body = {'provider': str(b['provider']), 'endpoint': str(b['endpoint'])}
            if b.get('input'):
                body['input'] = b['input']
        except Exception:
            return self.reply(400, {'error': 'bad request'})
        return self.reply(*forward('POST', '/v1/run', k, body))


if __name__ == '__main__':
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), Handler)
    print(f'爆款选题工作台已启动：http://127.0.0.1:{PORT}  （Ctrl+C 退出）')
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        sys.exit(0)
