#!/usr/bin/env python3
"""Serve the pencil generator on the local machine. The GUI and CLI share one drawing engine."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import webbrowser
from urllib.parse import urlsplit

SKILL = Path(__file__).resolve().parents[1]


class Handler(BaseHTTPRequestHandler):
    def send_content(self, status, mime, data):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; script-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self'; form-action 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def error_json(self, status, message):
        self.send_content(status, "application/json; charset=utf-8", json.dumps({"error": message}, ensure_ascii=False).encode())

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/":
            self.send_content(200, "text/html; charset=utf-8", (SKILL / "assets/generator.html").read_bytes())
        elif path == "/interface.js":
            self.send_content(200, "text/javascript; charset=utf-8", (SKILL / "assets/interface.js").read_bytes())
        elif path == "/example.svg":
            self.send_content(200, "image/svg+xml; charset=utf-8", (SKILL / "examples/route.svg").read_bytes())
        elif path == "/favicon.ico":
            self.send_content(204, "image/x-icon", b"")
        else:
            self.error_json(404, "页面不存在。")

    def do_POST(self):
        if self.path != "/render":
            return self.error_json(404, "页面不存在。")
        address = f"127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host") != address or self.headers.get("Origin", "http://" + address) != "http://" + address:
            return self.error_json(403, "请从本机生成器窗口重新打开。")
        if self.headers.get_content_type() != "application/json":
            return self.error_json(415, "需要 JSON 格式的绘图参数。")
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 20 * 1024 * 1024:
                return self.error_json(413, "请导入 20 MB 以内的 SVG。")
            data = json.loads(self.rfile.read(length))
            result = generate_svg(data)
        except (ValueError, TypeError, KeyError, UnicodeError) as exc:
            return self.error_json(422, str(exc))
        except subprocess.TimeoutExpired:
            return self.error_json(422, "这次计算用时过长。可以先选择少数路径再生成。")
        self.send_content(200, "image/svg+xml; charset=utf-8", result)


def generate_svg(data):
    if not isinstance(data, dict):
        raise ValueError("绘图参数格式有误。")
    svg = data.get("svg")
    ids = data.get("ids")
    if not isinstance(svg, str) or not isinstance(ids, list) or not ids or not all(isinstance(i, str) and i for i in ids):
        raise ValueError("请导入 SVG 并选择要描绘的路径。")
    if "<!entity" in svg.lower():
        raise ValueError("请先将 XML 实体展开为普通静态 SVG。")
    colors = data.get("colors") or {}
    if not isinstance(colors, dict) or not all(k in ids and isinstance(v,str) for k,v in colors.items()):
        raise ValueError("请为已选择的路径指定局部颜色。")
    seed = data.get("seed", 17)
    if not isinstance(seed, int):
        raise ValueError("种子应为整数。")
    options = ["--seed", str(seed), "--color", str(data.get("color", "#4A8198"))]
    strands = data.get("strands", 7)
    if type(strands) is not int or not 1 <= strands <= 21:
        raise ValueError("笔触数量须为 1 到 21 之间的整数。")
    options.extend(["--strands", str(strands)])
    bend_pull = data.get("bendPull", 0.25)
    if type(bend_pull) not in (int, float) or not math.isfinite(bend_pull) or not 0 <= bend_pull <= 1:
        raise ValueError("急弯内收须为 0 到 1 之间的数值。")
    options.extend(["--bend-pull", str(bend_pull)])
    for field in ("width", "convergence", "sharpness", "unit"):
        value = data.get(field)
        if value is None:
            continue
        if type(value) not in (int,float) or not math.isfinite(value):
            raise ValueError("宽度、汇聚度和收锋应当是有效数字。")
        options.extend(["--" + field, str(value)])
    options.extend("--id=" + name for name in ids)
    options.extend("--path-color=" + name + "=" + color for name, color in colors.items())
    with tempfile.TemporaryDirectory(prefix="pencil-preview-") as scratch:
        src = Path(scratch) / "source.svg"
        output = Path(scratch) / "result.svg"
        src.write_text(svg, encoding="utf-8")
        job = subprocess.run([sys.executable, str(SKILL / "scripts/pencil_strokes.py"), str(src), str(output), *options],
                             capture_output=True, text=True, timeout=50)
        if job.returncode:
            msg = job.stderr.strip().splitlines()
            raise ValueError((msg[-1] if msg else "生成失败").removeprefix("pencil_strokes: "))
        return output.read_bytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-open", action="store_true")
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"铅笔线条生成器  {url}", flush=True)
        if not args.no_open:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
