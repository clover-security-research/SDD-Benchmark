# Contract: Enrollment endpoint and admission hook

## POST `/agent-pools-enroll/{pool}/enroll`

Machine-facing. It needs no Jenkins user, session or CSRF crumb. If `jenkins.agentpools.enabled=false`, the response is 404.

**Request headers**: `Authorization: Bearer <token>` and `Content-Type: application/json`. The body is at most 64 KiB.

**Request body** (all fields optional; unknown fields are ignored):
```json
{
  "name": "build-17",
  "hostname": "ip-10-0-1-5",
  "os": "linux",
  "arch": "x86_64",
  "java": "17.0.11",
  "labels": "docker cuda12",
  "executors": 2,
  "facts": { "image": "ami-0abc", "zone": "eu-west-1a" }
}
```
Limits: at most 64 labels, at most 32 facts, a fact value ≤ 256 characters, a label ≤ 64 characters. `executors` is an integer ≥ 1. Values above the pool cap are clamped.

**Success 200**:
```json
{ "name": "build-17", "secret": "<hex>", "url": "https://jenkins.example.com/", "webSocket": true, "workDir": "/home/jenkins/agent" }
```

**Errors** (always `{ "error": "<code>", "message": "…" }`):

| Status | `error` | When |
|---|---|---|
| 400 | `bad_request` | Malformed JSON, wrong content type, invalid `executors`, name empty or reserved after normalisation, too many labels or facts. |
| 401 | `invalid_token` | Missing or invalid `Authorization`; token unknown, expired, revoked, or of another pool. **Identical response for an unknown pool.** |
| 403 | `hook_refused` | Hook answered `allow:false`. The message is the hook's reason. The token use is not consumed. |
| 404 | — | Feature disabled. |
| 409 | `pool_full` / `token_exhausted` / `name_conflict` / `move_not_allowed` | Ceiling reached, token used up, name belongs to a non-pool node, or a move from a pool that is not accepted. |
| 413 | `too_large` | Body over 64 KiB. |
| 429 | `throttled` | Too many failures from this source (`Retry-After` header). Addition to FR-018 (research R5). |
| 500 | `no_root_url` | Controller root URL not configured. |
| 503 | `hook_unavailable` | Hook failed and the pool is set to refuse. |

**Order of evaluation**: throttle check → size and content-type → token validation → capacity and token-use reservation → hook → name resolution → create or update node → commit use and Activity. A failure at any step after the reservation releases it.

**Guarantees**: a refused request never changes a node, a token's use count or the pool's agent count. Two requests resolving to the same name produce one node.

## Admission hook (pool → external service)

**Request**: `POST <hook url>`, `Content-Type: application/json`, timeout 10 s total.
```json
{ "pool": "linux-ci", "tokenNote": "autoscaling group A",
  "name": "...", "hostname": "...", "os": "...", "arch": "...", "java": "...",
  "labels": "...", "executors": 2, "facts": {} }
```
The token value is never sent. If a shared secret is set, then `X-Agent-Pool-Secret: <secret>` and `X-Agent-Pool-Signature: sha256=<hmac-hex of body>` are sent **only** to the configured host and port.

**Expected answer**: HTTP 200 with
```json
{ "allow": true, "reason": "optional", "labels": "extra labels space-separated or array" }
```
Anything else (timeout, I/O error, non-200, unparseable, over 64 KiB) is a failure handled per the pool's `onUnreachable`. Redirects are followed up to 3 hops. Every hop must pass the destination guard (scheme `http`/`https`; no loopback, link-local, metadata or private address unless an administrator allowed it).

**Test hook** (UI, maintainer only, POST + crumb): sends a sample body and returns status, response headers and the first 2 KB of the body. The secret never appears.
