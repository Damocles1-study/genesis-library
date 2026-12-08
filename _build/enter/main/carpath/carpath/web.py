"""一个很小的网页服务：/ 是画图的网页，/api/plan 返回 JSON。只用标准库。"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

from .drive import drive
from .plan import ALGOS

PAGE = """<!doctype html><meta charset="utf-8"><title>小车找路</title>
<style>body{font:15px sans-serif;background:#ece3cf;color:#1d1a16;margin:24px}canvas{background:#f3ebda;border:1px solid #cbbfa6}</style>
<h1>小车找路</h1><p><select id="a"><option>astar</option><option>bfs</option></select> <span id="s"></span></p>
<canvas id="c" width="640" height="400"></canvas>
<script>
const cv = document.getElementById('c'), g = cv.getContext('2d');
async function go(){
  const d = await (await fetch('/api/plan?algo=' + document.getElementById('a').value)).json();
  const k = Math.min(640 / d.w, 400 / d.h); let i = 0;
  document.getElementById('s').textContent = d.path ? '路长 ' + (d.path.length - 1) + ' 格，看过 ' + d.seen + ' 格，最大偏离 ' + d.report.worst_offset : '没有路';
  function frame(){
    g.clearRect(0, 0, 640, 400);
    d.rows.forEach((row, r) => row.forEach((x, c) => { g.fillStyle = x === '#' ? '#5b544a' : '#f3ebda'; g.fillRect(c * k, r * k, k - 1, k - 1); }));
    g.fillStyle = '#e0a24f'; (d.path || []).forEach(([r, c]) => g.fillRect(c * k + k / 3, r * k + k / 3, k / 3, k / 3));
    const t = d.track[Math.min(i, d.track.length - 1)];
    if (t) { g.fillStyle = '#9b2f4e'; g.beginPath(); g.arc(t[0] * k + k / 2, t[1] * k + k / 2, k / 3, 0, 7); g.fill(); }
    i++; if (i < d.track.length) requestAnimationFrame(frame);
  }
  frame();
}
document.getElementById('a').onchange = go; go();
</script>"""


def make_handler(grid):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            url = urlparse(self.path)
            if url.path == "/":
                self._send(200, PAGE.encode("utf-8"), "text/html; charset=utf-8")
            elif url.path == "/api/plan":
                algo = parse_qs(url.query).get("algo", ["astar"])[0]
                if algo not in ALGOS:
                    self._send(400, b'{"error": "unknown algo"}', "application/json")
                    return
                path, seen = ALGOS[algo](grid, grid.start, grid.goal)
                track, report = drive(grid, path) if path else ([], {})
                body = {"w": grid.w, "h": grid.h, "rows": grid.rows, "path": path, "seen": seen,
                        "track": [[round(x, 2), round(y, 2)] for x, y, _ in track], "report": report}
                self._send(200, json.dumps(body).encode("utf-8"), "application/json")
            elif url.path == "/health":
                self._send(200, b"ok\n", "text/plain")
            else:
                self._send(404, b"not found\n", "text/plain")

        def _send(self, code, body, ctype):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return Handler


def serve(grid, host="127.0.0.1", port=8000):
    httpd = ThreadingHTTPServer((host, port), make_handler(grid))
    print("serving on http://%s:%d  (Ctrl-C 停止)" % (host, port), flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nbye")
