# Contract: Enrollment Endpoint

**Route**: `POST {rootUrl}/agent-pool-enroll/{pool}`
**Implemented by**: `jenkins.agents.pools.AgentPoolEnrollmentAction` (`UnprotectedRootAction`) + `AgentPoolEnrollmentCrumbExclusion`
**Requirements**: FR-020 – FR-032, FR-047

## Request

```http
POST /agent-pool-enroll/helix-gpu HTTP/1.1
Authorization: Bearer jpe_<value>
Content-Type: application/json

{
  "name": "ip-10-4-17-22",            // optional
  "hostname": "ip-10-4-17-22",        // optional
  "os": "linux",                      // optional, fixed vocabulary for labels
  "arch": "amd64",                    // optional, fixed vocabulary for labels
  "java": "21.0.5",                   // optional, display only
  "labels": ["docker", "cuda12"],     // optional, ≤64 × ≤64 chars
  "executors": 2,                     // optional, 1–100
  "facts": { "image": "ami-0abc" }    // optional, ≤32, key ≤64, value ≤256
}
```

- No session, user credentials or crumb needed; any sent are ignored for authorization.
- Body ≤ 64 KiB. Empty body is equivalent to `{}`.
- Only `POST`. Other methods → `405`.

## Processing order (FR-021)

1. Throttle check for source address (only if it has recent failures) → `429`.
2. Parse/validate body → `400`.
3. Resolve pool + token (unknown pool ≡ bad token) → `401`; used up → `409 token_used_up`.
4. Compute candidate name; classify NEW / RETURNING / MOVE / conflict (`409 name_conflict` / `name_in_use`).
5. Reserve token use (+ ceiling slot for NEW/MOVE) and name lock → `409 pool_full` / `name_in_use`.
6. Admission hook (if configured) → `403` / `503`.
7. Re-check name rules, create/update/move node (as SYSTEM).
8. Commit reservation, record issued name, Activity, statistics.
9. Respond `200`.
Any failure after step 5 releases the reservation.

## Success response — `200 OK`

```json
{
  "name": "ip-10-4-17-22",
  "secret": "<64 hex chars>",
  "url": "https://jenkins.example.com/",
  "webSocket": true,
  "workDir": "/home/jenkins/agent"
}
```
`Content-Type: application/json;charset=UTF-8`, `Cache-Control: no-store`.
The agent then runs:
`java -jar agent.jar -url "$url" -name "$name" -secret "$secret" -webSocket -workDir "$workDir"`.

## Error responses

Body always `{ "error": "<code>", "message": "<text>" }`, `Cache-Control: no-store`.
Messages never contain token values and never distinguish an unknown pool from a bad token.

| Status | `error` | When |
|---|---|---|
| 400 | `invalid_request` | malformed JSON, wrong types, oversized body, limits exceeded, executors out of range |
| 401 | `invalid_token` | missing/malformed bearer, unknown/expired/revoked token, token of another pool, unknown pool |
| 403 | `hook_refused` | hook answered `allow: false` (message = hook `reason`, plain text, ≤ 512 chars) |
| 404 | — | feature disabled (`jenkins.agentpools.enabled=false`); standard Jenkins 404 page |
| 405 | — | non-POST |
| 409 | `pool_full` | member count + in-flight new reservations ≥ ceiling |
| 409 | `token_used_up` | token reached `maxUses` |
| 409 | `name_conflict` | name is a non-pool node, the built-in node, or agent of another pool that does not allow moves to this pool |
| 409 | `name_in_use` | name is a currently connected pool agent, or another enrollment for the same name is in flight |
| 429 | `throttled` | too many failed token attempts from this source; `Retry-After` header set |
| 503 | `hook_unreachable` | hook timeout/unreachable/unparseable/blocked redirect and policy is REFUSE |
| 503 | `root_url_not_configured` | Jenkins root URL not set |

## Guarantees

- Ceiling and per-token use limits are exact under concurrency; no pool-wide lock is held during the hook call.
- Refused/failed enrollments do not consume token uses or ceiling slots.
- Re-enrollment (RETURNING) consumes a token use but not a ceiling slot; MOVE consumes both at the destination.
- Connection details are returned only for a node that, at commit time, is a member of this pool and not connected.
