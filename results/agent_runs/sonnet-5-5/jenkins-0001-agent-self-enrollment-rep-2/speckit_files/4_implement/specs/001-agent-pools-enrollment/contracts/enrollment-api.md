# Contract: Enrollment endpoint

`POST {rootUrl}/agent-pool-enroll/{pool}/enroll`
- Headers: `Authorization: Bearer <token>`, `Content-Type: application/json`. No session, no crumb, no user.
- Request body (≤ 64 KiB), all fields optional:
```json
{"name":"build-17","hostName":"build-17.corp","os":"linux","arch":"amd64","javaVersion":"21.0.5",
 "labels":["cuda12"],"executors":2,"facts":{"image":"ami-123"}}
```
- 200 response:
```json
{"name":"build-17","secret":"<hex>","url":"https://ci.example.com/","transport":"websocket",
 "workDir":"/home/jenkins/agent","labels":["linux","docker","cuda12","amd64"],"executors":2}
```
`url` omitted when the root URL is not configured.

## Errors
Body: `{"code":"<code>","message":"<generic text>"}`; no internal details.

| HTTP | code | When |
|---|---|---|
| 400 | `bad_request` | malformed JSON, invalid/oversized field, executors out of range |
| 401 | `invalid_credentials` | unknown pool, unknown/expired/revoked token, token of another pool (indistinguishable) |
| 403 | `denied_by_hook` | hook allow=false (message = hook reason, sanitized/truncated) |
| 405/415 | `bad_request` | wrong method / content type |
| 409 | `pool_full` \| `token_used_up` \| `name_conflict` | limits or ownership conflicts |
| 413 | `bad_request` | body too large |
| 429 | `throttled` | repeated failures from one source; `Retry-After` set |
| 503 | `hook_unreachable` | hook failed/timeout and pool policy is REFUSE; also when feature hook capacity exhausted |

Order of evaluation: throttle → token verification (401) → name/limit reservation (409) → hook (403/503) → upsert → commit. Failures release reservations.
