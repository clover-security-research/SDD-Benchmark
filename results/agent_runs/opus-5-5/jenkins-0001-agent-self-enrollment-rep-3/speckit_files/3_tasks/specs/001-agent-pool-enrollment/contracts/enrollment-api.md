# Contract: Enrollment Endpoint

**Requirements**: FR-015 – FR-026, FR-039 · **Implemented by**: `EnrollmentAction` → `EnrollmentService`

## Request

```http
POST {rootUrl}agent-enrollment/{pool} HTTP/1.1
Authorization: Bearer {token}
Content-Type: application/json
Content-Length: ≤ 65536

{
  "name": "build-17",            // optional
  "hostname": "build-17.corp",   // optional
  "os": "linux",                 // optional
  "arch": "amd64",               // optional
  "java": "21.0.5",              // optional, stored as fact
  "labels": ["node20"],          // optional, ≤ 50 single label names
  "executors": 2,                // optional, 1..pool.maxExecutors
  "facts": { "image": "ami-0abc", "kernel": "6.8" }   // optional, ≤ 50, string values ≤ 1 KB
}
```

- `{pool}` is the pool name. An unknown pool gives the same response as a bad token (401).
- The request needs no session, cookie or crumb. Any that are sent are ignored, and the request is never treated as a logged-in user.
- A token in the query string (`?token=`, `?access_token=`, `?secret=`) causes `400 token_in_url` and is never evaluated.
- Methods other than `POST` return `405`.
- If `jenkins.agentpools.enabled=false`, the whole `/agent-enrollment/` path returns `404`.

## Processing order

1. Rate-limit check per source. A blocked source gets `429`.
2. Parse and validate the body. Failure gives `400`.
3. Look up the pool and the token hash. Failure gives `401`.
4. Reserve a token use. If none is left: `409 token_used_up`.
5. Reserve a ceiling slot. If none is free: `409 pool_full`. The slot is released again if step 7 resolves to "reuse".
6. Call the admission hook, if one is configured. A deny gives `403`. A failure gives `503`, or the enrollment continues if the pool's *if unreachable* setting allows it.
7. Resolve the name and apply the takeover rules. A refusal gives `409` (see research R-07).
8. Create, reuse or move the node.
9. Confirm the reservations, write Activity, notify listeners.
10. Respond `200`, or `201` if a new node was created.

Every failure after step 4 releases the reservations. Every refusal writes Activity `REFUSED` with its code, if the pool exists, and counts toward the failed-attempt limiter if the status is 400 or 401.

## Success response

`201 Created` for a new agent, `200 OK` for a reused or moved agent. `Content-Type: application/json;charset=utf-8`. `Cache-Control: no-store`.

```json
{
  "name": "build-17",
  "secret": "<64 hex chars, inbound agent secret>",
  "url": "https://jenkins.example.com/",
  "webSocket": true,
  "workDir": "/home/jenkins/agent",
  "executors": 2,
  "labels": ["linux", "docker", "node20", "amd64"],
  "pool": "arcadia-linux",
  "status": "created",                     // created | reused | moved
  "droppedLabels": []                      // labels removed by allowed-labels filter
}
```

- `url` is always `Jenkins.getRootUrl()`, the configured root URL. It is never derived from request headers. If no root URL is configured, the endpoint returns `503 root_url_not_configured`.
- Machines start the agent with `java -jar agent.jar -url {url} -name {name} -secret @{file} -webSocket -workDir {workDir}`.

## Error responses

Every error has `Content-Type: application/json` and `Cache-Control: no-store`, with this body:

```json
{ "error": "<code>", "message": "<human readable, no secrets>" }
```

| HTTP | `error` | When |
|---|---|---|
| 400 | `invalid_request` | non-JSON body, body over 64 KB, wrong content type, over 50 labels or facts, invalid label, invalid fact key or value, `executors` outside 1..max or not an integer |
| 400 | `token_in_url` | token-like query parameter present |
| 401 | `unauthorized` | unknown pool, missing or malformed header, unknown/expired/revoked/wrong-pool token, pool being deleted. **The body and headers are byte-identical in all these cases** (`message`: "Invalid or expired enrollment token") |
| 403 | `forbidden` | hook answered `allow: false`. `message` holds the hook's `reason`, escaped and at most 1 KB |
| 409 | `pool_full` | members plus reservations ≥ ceiling |
| 409 | `token_used_up` | `used + inFlight ≥ maxUses` |
| 409 | `agent_already_connected` | same-pool member with the resolved name is online or connecting |
| 409 | `name_conflict` | resolved name belongs to a non-pool node or to a pool that does not allow the move. No further detail is given |
| 429 | `rate_limited` | too many failed attempts from this source. Includes the `Retry-After` header (seconds) |
| 503 | `hook_unavailable` | hook timed out, unreachable, redirected off-origin, or gave an invalid or oversized answer, and the pool uses `REFUSE` |
| 503 | `root_url_not_configured` | controller root URL not set |

## Guarantees

- The token value is never logged, stored in plain text (except the encrypted current default token), echoed back, or sent to the hook.
- No response other than the success response contains a connection secret.
- Under N concurrent requests, at most `maxUses` succeed per token, and pool membership never exceeds `ceiling`.
- If an enrollment fails, it does not leave a node or a membership record behind.
