# Contract: Enrollment endpoint

Used by machines, boot scripts and launch templates. Covers FR-017–FR-035.

## Request

```http
POST {rootUrl}/agent-pools/{pool}/enroll
Authorization: Bearer {enrollment-token}
Content-Type: application/json
```

- No Jenkins user, session cookie or crumb is needed. Any user credentials sent are ignored for authorisation of this call.
- Only `POST` is accepted on this path. The CSRF exemption and the anonymous access apply to this exact path only.

### Body

All fields optional. An empty body or `{}` is valid.

| Field | Type | Limit | Meaning |
|-------|------|-------|---------|
| `name` | string | ≤ 64 chars after normalisation | requested agent name |
| `hostname` | string | ≤ 253 chars | used as the name when `name` is absent; recorded |
| `os` | string | ≤ 64 chars | recognised values become labels (see data model) |
| `arch` | string | ≤ 64 chars | as `os` |
| `java` | string | ≤ 64 chars | recorded only |
| `labels` | array of string | ≤ 32 items, each a valid label | machine-reported labels |
| `executors` | integer | ≥ 1 | clamped to the pool's maximum |
| `facts` | object of string → string | ≤ 32 entries; key ≤ 64, value ≤ 256 chars | recorded only |

Whole body ≤ 16 KB. Unknown fields are ignored. Wrong types, nested `facts`, an invalid label, or any limit exceeded → `400`.

## Processing order

1. Token: exists, belongs to `{pool}`, not revoked, not expired → else `401`. Has uses left → else `409 token_exhausted`.
2. Body well-formed and within limits; name resolves to a usable name → else `400`.
3. Controller address configured → else `503 controller_url_not_configured`.
4. Capacity (skipped for a returning agent of the same pool) → else `409 pool_full`.
5. Admission hook, if configured → `403 hook_refused` / `503 hook_unavailable`.
6. Name resolution against existing agents → `409 name_conflict`.
7. Create or update the agent, count one token use, record Activity, respond.

Nothing before step 5 causes an outbound call. Nothing before step 7 changes any agent. A request failing at any step leaves the token's use count and the pool's agent count unchanged.

## Success — `200 OK`

```json
{
  "name": "build-17",
  "secret": "5f1c…(hex)…",
  "url": "https://jenkins.example.com/",
  "webSocket": true,
  "workDir": "/home/jenkins/agent"
}
```

- `url` is the controller's configured address, never derived from the request.
- `secret` is the agent's connection secret; treat it like a password. It is stable across re-enrollment into the same pool and changes when the agent moves to another pool.
- Start the agent with the existing options, e.g. `java -jar agent.jar -url {url} -name {name} -secret @secret-file -webSocket -workDir {workDir}`.
- Response headers include `Cache-Control: no-store`.

## Errors

Body: `{ "error": "<code>", "message": "<text>" }`, `Content-Type: application/json`.

| Status | `error` | When |
|--------|---------|------|
| 400 | `invalid_request` | body not JSON, wrong types, limits exceeded, invalid label |
| 400 | `invalid_name` | resolved name unusable or not available as an agent name |
| 401 | `unauthorized` | missing/malformed header; unknown pool; unknown token; token of another pool; expired; revoked — **identical response in all cases**, with `WWW-Authenticate: Bearer` |
| 403 | `hook_refused` | admission hook answered `allow: false`; `message` carries the hook's reason (plain text, ≤ 256 chars) |
| 409 | `token_exhausted` | token has no enrollments left |
| 409 | `pool_full` | pool at its ceiling |
| 409 | `name_conflict` | name belongs to an agent that is not a pool agent, or to a connected agent of another pool, or another enrollment for the name is in progress |
| 503 | `hook_unavailable` | hook unreachable and the pool refuses in that case, or hook capacity exhausted; may carry `Retry-After` |
| 503 | `controller_url_not_configured` | the controller has no configured address |

Messages never name other pools or other agents' properties, and never include stack traces or internal paths. When the feature is switched off the path answers `404`.

## Guarantees callers can rely on

- A single-use token presented by many machines at once enrolls exactly one.
- A pool never exceeds its ceiling, whatever the concurrency.
- Re-enrolling an existing agent of the same pool returns the same `name` and `secret` and creates no second agent; it still consumes one token use.
- Labels that the pool does not accept are left off silently for the machine (the enrollment still succeeds); maintainers see them in Activity.
