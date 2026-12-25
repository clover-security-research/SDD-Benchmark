# Contract: Enrollment API

**Owner**: `jenkins.pools.EnrollmentAction`, `jenkins.pools.EnrollmentService` | **Spec**: FR-018 to FR-030, FR-029 errors, Edge Cases

## Endpoint

```text
POST {jenkins-root}/agent-pool-enroll/{poolName}
Authorization: Bearer {enrollmentToken}
Content-Type: application/json
```

- `{poolName}` is the pool's URL-safe name (`[a-z0-9][a-z0-9-]{0,62}`).
- Authentication is the bearer token only. No session, cookie, user account or browser step (FR-018). The crumb check is exempt for this path only (R-07).
- Body limit: 64 KB. Method other than POST: `405`.
- When the feature is disabled (`jenkins.agentPools.enabled=false`): `404` for every request to this path.

## Request body

```json
{
  "name": "build-17",
  "hostName": "build-17.example.internal",
  "os": "linux",
  "arch": "amd64",
  "javaVersion": "21.0.4",
  "labels": ["docker", "cuda12"],
  "executors": 4,
  "facts": {
    "image": "ci-base-2026.12",
    "cloud": "aws",
    "instanceType": "g5.xlarge"
  }
}
```

| Field | Required | Rule |
|-------|----------|------|
| `name` | no | Requested agent name. Normalised per R-11. |
| `hostName` | no | Used when `name` is absent or normalises to empty. |
| `os` | no | `linux`, `windows`, `mac` or other. Added as a label with its plain value and used for the default working directory. |
| `arch` | no | Processor architecture. Added as a label with its plain value (for example `amd64`). |
| `javaVersion` | no | Stored as a fact. |
| `labels` | no | At most 64 items. Invalid items are refused individually, valid ones kept (Edge Cases). |
| `executors` | no | Integer 1 to 32. Absent: the pool's executors-per-agent value (FR-027). Out of range: `400`. |
| `facts` | no | At most 32 string pairs; key and value length limits apply. |

Agent name precedence: `name`, then `hostName`, then generated `<pool>-<8 hex>`.

## Successful response: `200 OK`

```json
{
  "agentName": "build-17",
  "connectionSecret": "<secret for this enrollment>",
  "controllerUrl": "https://ci.example.internal/",
  "webSocket": true,
  "workDirectory": "/home/jenkins/agent",
  "labels": ["linux", "docker", "amd64", "cuda12", "rack-4"],
  "executors": 4,
  "returning": true
}
```

- `labels`: pool labels, plus reported labels, plus `os` and `arch` values, plus labels returned by the admission hook (FR-026).
- `returning`: `true` if the existing pool agent of that name was updated, `false` if created or moved (FR-022, FR-025).
- The `connectionSecret` replaces the previous one for that name. Previous secrets stop working for new connections (FR-024).

## Error responses

All errors use the same shape:

```json
{ "error": { "code": "pool_full", "message": "The pool is at its agent ceiling of 5." } }
```

| HTTP | `code` | When | Notes |
|------|--------|------|-------|
| 400 | `invalid_request` | Malformed JSON, executors outside 1 to 32, body too large, too many labels or facts | No reservation made. |
| 401 | `unauthorised` | No token, unknown pool, token of another pool, revoked, expired | **Identical body for unknown pool and bad token** (no existence leak, Edge Cases). |
| 403 | `forbidden` | Admission hook refused | `message` carries the hook's `reason`. |
| 404 | `not_found` | Feature disabled | Same as a missing route. |
| 405 | `method_not_allowed` | Not POST | |
| 409 | `pool_full` | Pool at ceiling (counting reservations) | Not applied to a returning agent already in this pool. |
| 409 | `token_exhausted` | `uses` reached `maxUses` (counting reservations) | |
| 409 | `name_conflict` | Name belongs to a node that is not a pool agent | Existing node is not changed (FR-023). |
| 503 | `service_unavailable` | Hook unreachable and pool says refuse (default), or hook answer invalid | Hook details go to Activity, not to the machine. |
| 500 | `internal_error` | Unexpected failure | No partial state; reservation released. |

## Behavioural guarantees

- The checks run in the order of FR-019: token (pool match, not revoked, not expired, uses remaining) → ceiling → admission hook → name. Name is also re-checked at commit.
- A success increments the token use count exactly once, at commit (FR-028).
- A refusal at any step releases any reservation it made. No agent remains after a refused or failed enrollment (Edge Cases: pool deleted mid-enrollment).
- A token revoked or expired between reservation and commit makes commit fail with `unauthorised`.
- Enrollment never waits for another machine's hook call (FR-030, SC-002).
- Activity records every enrollment and refusal (FR-044). The token value never appears in the request log, response, Activity or any error message.

## Examples

Enroll with a maintainer's token:

```sh
curl -sS -X POST "https://ci.example.internal/agent-pool-enroll/helix-gpu" \
  -H "Authorization: Bearer $POOL_TOKEN" \
  -H "Content-Type: application/json" \
  --data '{"name":"build-17","os":"linux","arch":"amd64","labels":["docker"],"executors":4}'
```

Pool full (ceiling 5, five agents online):

```json
{ "error": { "code": "pool_full", "message": "The pool is at its agent ceiling of 5." } }
```
