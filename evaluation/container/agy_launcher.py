"""Runs Antigravity CLI (agy) behind a relay to the Gemini API, inside the agent's container.

    python3 -I agy_launcher.py <model> agy ...

Why a relay (agy 1.6.4, tested 2026-12-24):
- An agent may start subagents on another model (invoke_subagent's Model: flash, flash_lite, pro). The relay sends every
  agent's request to <model>, as CLAUDE_CODE_SUBAGENT_MODEL_FORCE does for Claude Code. Requests that are not an agent's
  (without agent tools, e.g. web search) keep their model.
- agy's own usage totals leave out the subagents. The relay counts the tokens of every answer, per model, and prints them
  as the transcript's last line: {"event": "api_usage", "total_cost_usd": ..., "models": {...}, "redirected": {...}, "errors": {...}}.
  total_cost_usd: at the prices in $SSD_GEMINI_PRICES, {"<model>": [input, cached input, output] in USD per 1M tokens}.
- agy gives up after 3 failed requests in 4 seconds, which would end an hours-long run when the API is busy for a moment. The
  relay tries again for up to RETRY_FOR_S seconds before it passes an error on ("retries" in the last line).
- With $SSD_VERTEX_PROJECT set, the requests go to Google Cloud's Vertex AI instead of the Gemini API, with the access token
  in $SSD_VERTEX_TOKEN_FILE (renewed from outside; the service account's key never enters the container).
The relay changes nothing else: headers (with the API key), bodies and streamed answers pass through as they are.
"""
import http.client
import http.server
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
from urllib.parse import urlsplit

PROJECT, TOKEN_FILE = os.environ.get("SSD_VERTEX_PROJECT"), os.environ.get("SSD_VERTEX_TOKEN_FILE")
UPSTREAM = urlsplit(os.environ.get("SSD_GEMINI_UPSTREAM")
                    or ("https://aiplatform.googleapis.com" if PROJECT else "https://generativelanguage.googleapis.com"))
MODEL_PATH = re.compile(r"(/models/)([^/:?]+)(:(?:stream)?[gG]enerateContent)")
AGENT_TOOLS = {"run_command", "edit_file", "write_file", "read_file"}
HOP = {"host", "connection", "keep-alive", "transfer-encoding", "content-length", "accept-encoding", "te", "upgrade", "proxy-authorization"}
FIELDS = {"promptTokenCount": "prompt", "cachedContentTokenCount": "cached", "candidatesTokenCount": "answer",
          "thoughtsTokenCount": "thinking", "toolUsePromptTokenCount": "tool_prompt"}
RETRY_STATUS, RETRY_FOR_S = {429, 500, 502, 503, 504}, 900
model, lock = sys.argv[1], threading.Lock()
usage, redirected, errors, retries = {}, {}, {}, {}


def is_agent(body: bytes) -> bool:
    try:
        tools = json.loads(body).get("tools") or []
    except (ValueError, AttributeError):
        return False
    return any(f.get("name") in AGENT_TOOLS for t in tools for f in t.get("functionDeclarations") or t.get("function_declarations") or [])


def record(name: str, meta: dict) -> None:
    with lock:
        u = usage.setdefault(name, {"calls": 0, **{v: 0 for v in FIELDS.values()}})
        u["calls"] += 1
        for k, v in FIELDS.items():
            u[v] += meta.get(k) or 0


class Relay(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def forward(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        path, m = self.path, MODEL_PATH.search(self.path)
        used = m.group(2) if m else None
        if m and used != model and is_agent(body):
            path = path[:m.start(2)] + model + path[m.end(2):]
            with lock:
                redirected[used] = redirected.get(used, 0) + 1
            used = model
        headers = {k: v for k, v in self.headers.items() if k.lower() not in HOP}
        conn, started = None, False
        try:
            if PROJECT:
                path = re.sub(r"^/v1(?:beta|alpha)?/models/", f"/v1beta1/projects/{PROJECT}/locations/global/publishers/google/models/", path)
                headers = {k: v for k, v in headers.items() if k.lower() not in ("x-goog-api-key", "authorization")}
            conn, answer = self.ask(UPSTREAM.path.rstrip("/") + path, body, headers)
            self.send_response(answer.status)
            for k, v in answer.getheaders():
                if k.lower() not in HOP:
                    self.send_header(k, v)
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            started, seen = True, bytearray()
            while chunk := answer.read1(65536):
                self.wfile.write(b"%x\r\n%s\r\n" % (len(chunk), chunk))
                self.wfile.flush()
                if m:
                    seen += chunk
            self.wfile.write(b"0\r\n\r\n")
            if answer.status >= 400:
                with lock:
                    errors[str(answer.status)] = errors.get(str(answer.status), 0) + 1
            elif m:
                record(used, last_usage(bytes(seen)))
        except (OSError, http.client.HTTPException) as e:
            with lock:
                errors[type(e).__name__] = errors.get(type(e).__name__, 0) + 1
            self.close_connection = True
            if not started:
                try:
                    self.send_error(502, "relay: " + type(e).__name__)
                except OSError:
                    pass
        finally:
            if conn:
                conn.close()

    def ask(self, path: str, body: bytes, headers: dict) -> tuple:
        """Send the request; while the API is busy or unreachable, wait and send it again. -> (connection, answer)"""
        cls = http.client.HTTPSConnection if UPSTREAM.scheme == "https" else http.client.HTTPConnection
        start, wait = time.time(), 2
        while True:
            conn, why = cls(UPSTREAM.hostname, UPSTREAM.port, timeout=900), None
            try:
                if PROJECT:  # read each time: a step can last longer than a token
                    with open(TOKEN_FILE) as f:
                        headers["Authorization"] = "Bearer " + f.read().strip()
                conn.request(self.command, path, body or None, headers)
                answer = conn.getresponse()
                if answer.status not in RETRY_STATUS:
                    return conn, answer
                why = str(answer.status)
                asked = answer.getheader("Retry-After") or ""
                pause = min(max(wait, int(asked) if asked.isdigit() else 0), 120)
                if time.time() - start + pause > RETRY_FOR_S:
                    return conn, answer
            except (OSError, http.client.HTTPException) as e:
                why, pause = type(e).__name__, wait
                if time.time() - start + pause > RETRY_FOR_S:
                    conn.close()
                    raise
            conn.close()
            with lock:
                retries[why] = retries.get(why, 0) + 1
            time.sleep(pause)
            wait = min(wait * 2, 60)

    do_GET = do_POST = do_DELETE = do_PATCH = do_PUT = forward


def last_usage(answer: bytes) -> dict:
    """usageMetadata of an answer: a JSON object, or the last one of a stream (its counts are cumulative)."""
    found = {}
    for line in answer.split(b"\n"):
        if b"usageMetadata" in line and line.startswith(b"data:"):
            try:
                found = json.loads(line[5:]).get("usageMetadata") or found
            except ValueError:
                pass
    if not found:
        try:
            data = json.loads(answer)
            found = (data[-1] if isinstance(data, list) else data).get("usageMetadata") or {}
        except (ValueError, AttributeError, IndexError):
            pass
    return found


def cost(prices: dict) -> tuple:
    """(USD at list price, the models that have no price). Cached tokens are part of the prompt; thinking is billed as output."""
    total, unpriced = 0.0, []
    for name, u in usage.items():
        if name not in prices:
            unpriced.append(name)
            continue
        p_in, p_cached, p_out = prices[name]
        total += ((u["prompt"] - u["cached"] + u["tool_prompt"]) * p_in + u["cached"] * p_cached + (u["answer"] + u["thinking"]) * p_out) / 1e6
    return round(total, 6), unpriced


def main():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Relay)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    env = {**os.environ, "GOOGLE_GEMINI_BASE_URL": f"http://127.0.0.1:{server.server_address[1]}"}
    env.pop("SSD_GEMINI_UPSTREAM", None)
    child = subprocess.Popen(sys.argv[2:], env=env)
    for s in (signal.SIGTERM, signal.SIGINT):
        signal.signal(s, lambda n, _: child.send_signal(n))
    code = child.wait()
    with lock:
        usd, unpriced = cost(json.loads(os.environ.get("SSD_GEMINI_PRICES") or "{}"))
        print(json.dumps({"event": "api_usage", "total_cost_usd": usd, "unpriced": unpriced, "model": model, "models": usage,
                          "redirected": redirected, "retries": retries, "errors": errors}), flush=True)
    sys.exit(code if code >= 0 else 128 - code)


if __name__ == "__main__":
    main()
