#!/usr/bin/env python3
"""The results report with checkboxes to choose the models, on this computer. From the evaluation folder:

    python3 scripts/serve_report.py --port 8000     # then open http://localhost:8000/report.html

report.html?m=<model>&m=<model> is the report on these models only: every number, chart and total is computed again from
results/tables/ (scripts/build_report.py).
"""
import argparse
import functools
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import sys

if __package__ in (None, ""):  # run as `python3 scripts/<name>.py` from the evaluation folder
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import build_report as build  # noqa: E402

_lock = threading.Lock()


@functools.lru_cache(maxsize=30)
def page(models: tuple) -> bytes:
    return build.report_page(*build.only_models(data(), models)).encode()


@functools.lru_cache(maxsize=1)
def data() -> dict:
    return build.load()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        url = urlparse(self.path)
        if url.path not in ("/", "/report.html"):
            return self.send_error(404)
        chosen = parse_qs(url.query).get("m") or []
        try:
            with _lock:
                body, code = page(tuple(m for m in build.MODELS if m in chosen) or tuple(build.MODELS)), 200
        except Exception:  # noqa: BLE001  the details go to the terminal
            traceback.print_exc()
            body, code = b"The report could not be made for these models; see the terminal.", 500
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    print(f"http://localhost:{args.port}/report.html", flush=True)
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
