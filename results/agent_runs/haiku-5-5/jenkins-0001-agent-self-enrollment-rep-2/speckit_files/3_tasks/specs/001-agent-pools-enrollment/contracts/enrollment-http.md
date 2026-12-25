# Contract: Enrollment HTTP interface

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Data model**: [data-model.md](../data-model.md)

This is the interface machines and bootstrap snippets call. The spec treats its path, bearer header and JSON field names as stable (spec Assumptions, FR-016).

## Endpoint

```text
POST {controllerRootUrl}/agent-pools/{pool}/enroll
```

- `{pool}`: the pool's URL-safe name.
- `{controllerRootUrl}`: the controller's configured root URL. The response's `controllerUrl` uses the same value (FR-045).
- No Jenkins user, session or crumb is required (FR-016). The endpoint is exempt from the crumb filter only for this path (research R-1).
- Served over HTTPS in production. Plain HTTP is accepted only if the instance itself is served over HTTP.

## Request

Headers:

```text
Authorization: Bearer <enrollment-token>
Content-Type: application/json
```

Body (`EnrollmentRequest`, data-model.md):

```json
{
  "name": "build-17",
  "hostname": "build-17.internal",
  "os": "linux",
  "arch": "amd64",
  "javaVersion": "21.0.4",
  "labels": ["docker", "cuda12"],
  "executors": 2,
  "facts": { "cloud": "aws", "instanceType": "g5.xlarge", "image": "ubuntu-24.04-cuda12" }
}
```

Field rules:
- All fields are optional except `os`, `arch` and `javaVersion`.
- `name` is resolved in this order: `name`, then `hostname`, then `<pool>-<8 lowercase hex>` (FR-018). Invalid characters become `-`.
- `labels` are self-reported. Reserved labels are dropped and recorded in Activity; the request still succeeds (FR-029, Edge Cases).
- `executors` must be a positive integer if present; otherwise the pool default applies (FR-023).

## Success: `200 OK`

```json
{
  "name": "build-17",
  "secret": "<64 hex characters, shown to the machine once>",
  "controllerUrl": "https://jenkins.example.com/",
  "websocket": true,
  "workDir": "/home/jenkins/agent",
  "labels": ["linux", "amd64", "docker", "cuda12", "rack-b4"],
  "executors": 2,
  "pool": "arcadia-linux"
}
```

- `secret` is a fresh value. The previous secret for this agent stops working immediately (FR-024, Assumptions).
- `websocket` is always `true` for pool agents in v1, which means the agent connects over the existing WebSocket inbound transport. The field is kept so clients can rely on it (FR-024).
- `workDir` is the pool's remote root, or the Windows default when `os` is `windows`.
- `labels` is the recomputed label set (FR-022). It is informational: the controller is the source of truth.
- The response must not echo the token value (NFR-004).
- Each successful enrollment increments the token's use count by one, including re-enrollments (FR-025).

## Errors

All errors are JSON (FR-026):

```json
{ "error": "token_used_up", "message": "This enrollment token has no uses left." }
```

| HTTP | `error` | When | Source |
|---|---|---|---|
| 400 | `invalid_request` | body is not JSON, required field missing, bad `executors` | Data model |
| 401 | `unauthorized` | missing `Authorization`, unknown token, token of another pool, revoked, or expired; also pool deleted during enrollment | FR-017, FR-026, Edge Cases |
| 403 | `hook_refused` | admission hook answered allow false; `reason` included in `message` | FR-026, User Story 5 |
| 409 | `pool_full` | pool has reached its agent ceiling (checked before and at commit) | FR-026, US6 |
| 409 | `token_used_up` | token has no uses left (checked before and at commit) | FR-026, US6 |
| 409 | `name_conflict` | resolved name is an existing node that is not a pool agent; node unchanged | FR-020 |
| 429 | `rate_limited` | too many failed token lookups from this source address | FR-013, research R-5 |
| 503 | `hook_unreachable` | hook unreachable, timed out or unparseable, and the pool requires refusal | FR-026, FR-031 |

Error precedence follows FR-017: token checks first (401), then ceiling (409), then hook (403 or 503), then commit-time re-checks (409).

A refused enrollment changes nothing except the Activity entry and, for an unknown token, the rate-limit counter (FR-017).

## Headers and status on success/failure

- `Content-Type: application/json; charset=UTF-8` on every response.
- `Cache-Control: no-store` on success (the body holds a connection secret).
- Responses must not include the token value, the connection secret of any other agent, or the hook secret (NFR-004).

## Bootstrap snippet use

The snippets in the Bootstrap tab (FR-014) call this endpoint with `curl` (cloud-init, systemd, DaemonSet) or `Invoke-RestMethod` (Windows service), then start the inbound agent with `secret`, `name`, `controllerUrl` and `workDir`. They must work without a manual step (FR-015). The snippet's default token is the pool's current default token (FR-012).

## Concurrency and timing (NFR-001, NFR-002)

- Requests run concurrently. No lock is held during the admission hook call (FR-028).
- Ceiling and token-use checks are re-validated at commit. A request that passed the hook can still get `409` (spec Edge Cases).
- Target: p95 under 500 ms without a hook; 300 concurrent requests complete within 60 s.
