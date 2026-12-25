# Contract: Enrollment endpoint

`POST {rootUrl}/agent-pools/{pool}/enroll`
Headers: `Authorization: Bearer <token>`, `Content-Type: application/json`. No session or crumb.

## Request body (≤ 64 KB)
```json
{"name":"build-17","hostname":"build-17.corp","os":"linux","arch":"amd64","java":"17","labels":"docker cuda12","executors":4,"facts":{"image":"ami-123"}}
```
All fields optional. `labels` may be a space-separated string or an array of strings. `executors` is an integer 1..256.

## Success: 200
```json
{"name":"build-17","secret":"…","url":"https://ci.example.com/","webSocket":true,"workDir":"/home/jenkins/agent"}
```

## Errors (JSON `{"error": "<code>", "message": "…"}`)
| Status | error codes | When |
|---|---|---|
| 400 | `bad_request` | invalid JSON, wrong types, executors out of range |
| 401 | `unauthorized` | missing/malformed header; unknown pool; unknown, expired, revoked token; token of another pool (identical responses) |
| 403 | `hook_refused` | hook returned `allow:false` (message carries the hook's reason) |
| 409 | `pool_full`, `token_exhausted`, `name_conflict`, `agent_connected` | see FR-016, FR-019 |
| 413 | `payload_too_large` | body over cap |
| 429 | `throttled` | too many recent failures from the source (`Retry-After`) |
| 503 | `hook_unavailable`, `controller_url_not_configured` | hook failure under *refuse*; non-200/unparseable hook answer |

Check order: token → ceiling → hook → name → create/update → token use + activity → response (FR-014).
A failed request creates no node and changes no token use (FR-022).
