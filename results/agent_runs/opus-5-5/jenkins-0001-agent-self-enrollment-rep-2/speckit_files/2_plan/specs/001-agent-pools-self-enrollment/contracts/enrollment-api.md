# Contract: Enrollment API

**Requirements**: FR-020 – FR-033 | **Implemented by**: `jenkins.agentpools.AgentPoolEnrollmentAction` (UnprotectedRootAction) → `EnrollmentService`

## Endpoint

```http
POST {rootUrl}agent-pools-enroll/{pool}
Authorization: Bearer {token}
Content-Type: application/json
Accept: application/json
```

- No Jenkins user, session, API token or crumb is required (exempted by `AgentPoolEnrollmentAction.CrumbExclusionImpl` for the path prefix `/agent-pools-enroll/` only).
- Methods other than `POST` → `405`. Requests with an `Authorization` scheme other than `Bearer`, or with no `Authorization` header → `401`.
- `{pool}` is the pool name; an unknown pool → `401 unauthorized` (identical to a bad token, so pool names cannot be enumerated anonymously).
- When `jenkins.agentpools.enabled=false`, the URL is not mounted → `404`.

## Request body

Max 64 KB (`413` is **not** used; oversize → `400 bad_request`).

```json
{
  "name": "ip-10-4-17-22",
  "hostname": "ip-10-4-17-22",
  "os": "linux",
  "arch": "amd64",
  "javaVersion": "21.0.5",
  "labels": ["docker", "cuda12"],
  "executors": 2,
  "facts": { "image": "ami-0abc123", "zone": "eu-west-1b" }
}
```

| Field | Type | Required | Rules |
|---|---|---|---|
| `name` | string | no | ≤ 256 chars before normalisation; see name resolution |
| `hostname` | string | no | ≤ 256 chars |
| `os` | string | recommended | ≤ 256 chars; normalised to a label atom (lower-case); added as label |
| `arch` | string | recommended | as `os` |
| `javaVersion` | string | no | ≤ 256 chars, stored as fact |
| `labels` | array of strings **or** space-separated string | no | ≤ 50 atoms, each `[A-Za-z0-9_.+-]{1,256}` |
| `executors` | integer | no | 1 … pool `maxExecutorsPerMachine`; default pool `executorsPerAgent` |
| `facts` | object<string,string> | no | ≤ 50 entries; keys `[A-Za-z0-9_.-]{1,64}`; values ≤ 256 chars |

Unknown fields are ignored.

**Name resolution** (FR-026, FR-028): `name` → `hostname` → `{pool}-{8 hex}`; invalid characters → `-`, leading `.` stripped, truncated to 64; empty ⇒ next source. If the result is a non-pool node (manual, cloud, built-in, or a `PoolAgent` not listed in a pool registry) → generated name and `NAME_COLLISION` Activity entry.

## Processing order (normative)

1. Throttle check by source address (→ 429).
2. Parse & validate body (→ 400). *Rationale for order*: malformed requests must not consume token uses; they are not authentication failures, so they do not count toward throttling.
3. Token verification against the addressed pool (→ 401; counts as an authentication failure for throttling).
4. **Reserve** under lock: token state (`USED_UP` → 409), name classification (online own agent → 409 `name_in_use`; other pool agent offline → move rules → 409 `pool_move_not_permitted`), ceiling (→ 409 `pool_full`).
5. Admission hook (unlocked) (→ 403 / 503).
6. **Commit** under lock: create or update node, registry, token use, Activity, persist (→ 200).
7. Any failure after 4 releases the reservation.

## Success response — `200 OK`

```json
{
  "name": "ip-10-4-17-22",
  "secret": "4f1c…(64 hex)",
  "url": "https://ci.example.com/",
  "webSocket": true,
  "workDir": "/home/jenkins/agent",
  "pool": "helix-gpu",
  "labels": ["amd64", "cuda12", "docker", "gpu", "linux"],
  "executors": 2,
  "returning": false,
  "agentJarUrl": "https://ci.example.com/jnlpJars/agent.jar"
}
```

- `secret` = `JnlpAgentReceiver.SLAVE_SECRET.mac(name)`; the agent connects with `java -jar agent.jar -url {url} -name {name} -secret {secret} -webSocket -workDir {workDir}`.
- `url` = configured root URL (`Jenkins.get().getRootUrl()`); if unset, the request URL's base is used and the response adds `"warning": "root_url_not_configured"`.
- Response header `Cache-Control: no-store`.

## Error responses

Body shape for every error (`Content-Type: application/json`, `Cache-Control: no-store`):

```json
{ "error": "pool_full", "message": "Pool 'helix-gpu' has reached its ceiling of 40 agents." }
```

| HTTP | `error` | When | Side effects |
|---|---|---|---|
| 400 | `bad_request` | malformed JSON, > 64 KB, > 50 labels/facts, invalid atoms/keys, value > 256 chars, executors non-numeric / < 1 / > max | none |
| 401 | `unauthorized` | missing/unknown/expired/revoked/wrong-pool token, unknown pool, pool deleted mid-enrollment — **same message for all** (`"Invalid enrollment token."`) | throttle counter +1 |
| 403 | `forbidden` | hook answered `allow: false`; `message` = hook `reason` (≤ 256 chars, plain text) | Activity `REFUSED` |
| 409 | `pool_full` | new agent would exceed ceiling | Activity `REFUSED` |
| 409 | `token_used_up` | token reached `maxUses` | Activity `REFUSED` |
| 409 | `name_in_use` | resolved name is an online agent of this pool, or is reserved by a concurrent enrollment | Activity `REFUSED` |
| 409 | `pool_move_not_permitted` | resolved name is an agent of another pool that this pool does not accept, or that agent is online | Activity `REFUSED` in both pools |
| 429 | `throttled` | > 20 auth failures in the last 60 s from this source; header `Retry-After: <seconds>` | one Activity entry per source per minute |
| 503 | `hook_unavailable` | hook timeout / non-200 / invalid JSON / disallowed redirect and pool `onUnreachable = REFUSE` | Activity `HOOK_CALLED` + `REFUSED` |

No error consumes a token use or creates/modifies a node (FR-024, edge cases).

## Guarantees

- Ceiling and token `maxUses` are never exceeded under concurrency (FR-021, SC-003).
- Hook latency of one request does not delay other requests (FR-025).
- Response sent only after node, registry, token use and Activity are persisted (restart safety).
- Token comparison is constant-time per pool (FR-015).
