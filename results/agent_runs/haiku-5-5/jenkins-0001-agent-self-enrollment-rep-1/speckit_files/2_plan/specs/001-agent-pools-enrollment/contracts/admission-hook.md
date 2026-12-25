# Contract: Admission Hook (outbound)

**Feature**: `001-agent-pools-enrollment` | **Covers**: FR-032 to FR-037, FR-038, A-10, A-11, A-12 | **Research**: R7, R12

Jenkins calls this contract on the pool's configured URL before admitting a machine. The hook is written and run by the maintainer; Jenkins is the client.

## Request

```http
POST {hookUrl} HTTP/1.1
Content-Type: application/json
Accept: application/json
User-Agent: Jenkins/{version} (agent pools)
X-Jenkins-Agent-Pool-Secret: <shared secret>   (only if a secret is configured)
```

The shared secret header is sent only when the target scheme, host and port equal those of the configured hook URL (FR-035, A-11). It is never sent after a redirect to another origin.

### Body

```json
{
  "pool": "production-linux",
  "tokenNote": "asg-prod-2026-12",
  "request": {
    "name": "build-17",
    "hostname": "build-17.internal",
    "os": "linux",
    "arch": "amd64",
    "javaVersion": "21.0.4",
    "labels": ["docker", "cuda12"],
    "executors": 2,
    "facts": { "image": "ubuntu-24.04-ci-2026-12" }
  }
}
```

- `request` is the enrollment body exactly as received, after the secret-key filtering in the enrollment contract.
- The token value, token id, connection secret and agent secret are never included (FR-033, A-10).
- `tokenNote` is `null` when the token has no note.

## Response

The hook answers with a JSON object:

```json
{
  "allow": true,
  "reason": "Host is in the approved inventory.",
  "labels": ["rack-b4"]
}
```

| Field | Type | Required | Rules |
|---|---|---|---|
| `allow` | boolean | yes | `true` admits; `false` refuses (FR-034). |
| `reason` | string | no | Max 500 characters, truncated beyond that. Returned to the caller on deny. |
| `labels` | array of string | no | Each passes the label rules (R13). Invalid labels refuse the enrollment with `invalid_request` and are not partially applied (FR-028). |

## Outcome mapping

| Hook result | Pool setting `refuseWhenUnreachable = true` (default) | Setting `false` |
|---|---|---|
| `2xx`, valid JSON, `allow: true` | Admit, apply `labels` | Same |
| `2xx`, valid JSON, `allow: false` | Refuse with `forbidden` and `reason` | Same |
| Timeout after 10 s (connect or read) | Refuse with `service_unavailable` | Admit without hook labels |
| Connection error | Refuse with `service_unavailable` | Admit without hook labels |
| Non-2xx status | Refuse with `service_unavailable` | Admit without hook labels |
| 2xx with unparseable or non-object body | Refuse with `service_unavailable` | Admit without hook labels |

Every outcome writes a `HOOK_CALL` activity entry with the status code (or error type) and latency. For non-2xx and unparseable answers, the first 2 KB of the response body is recorded (FR-045).

## Redirects and timeouts

- Timeout: 10 seconds, applied to the connection and to the read (FR-035).
- Redirects (301, 302, 303, 307, 308) are followed manually, up to 3 hops. A redirect loop or a hop beyond the limit counts as unreachable.
- The request body is resent on 307 and 308 only. For 301, 302 and 303 the request becomes a `GET` without a body, matching the HTTP specification. The hook must therefore not rely on redirects for its decision.
- Proxy settings come from the instance's `ProxyConfiguration` for the target host (FR-038).

## Test hook (Settings tab)

The Test hook action sends a sample request with this body:

```json
{
  "pool": "<pool name>",
  "tokenNote": null,
  "request": { "name": "hook-test-0", "hostname": "hook-test-0.invalid", "os": "linux", "arch": "amd64", "labels": [], "facts": {} }
}
```

It displays the status code, the response headers and the response body. It never creates an agent, never consumes a token use and never applies labels (FR-037, US5 scenario 5). The response headers shown to the maintainer exclude `Set-Cookie`. The shared secret is never displayed.

## Example hook (for the Independent Test in spec US5)

```python
# Example only. Not part of the Jenkins codebase.
from http.server import BaseHTTPRequestHandler, HTTPServer
import json

ALLOWED = {"allowed-01"}

class Hook(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        host = body["request"].get("hostname") or body["request"].get("name")
        ok = host in ALLOWED
        out = {"allow": ok, "reason": None if ok else "Host not in inventory",
               "labels": ["rack-b4"] if ok else []}
        data = json.dumps(out).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

HTTPServer(("127.0.0.1", 8099), Hook).serve_forever()
```
