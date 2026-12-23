# Agent Pool Interface Contracts

This contract covers the public machine enrollment request and the authenticated Jenkins API/CLI surfaces. Management UI mutations use authenticated POST requests with Jenkins' normal crumb protection and the same service authorization described below.

## Public machine enrollment

### Request

`POST /agentPools/{poolId}/enroll`

Headers:

```http
Content-Type: application/json
Authorization: Bearer <enrollment-token>
```

The request is public only at this endpoint. It requires no Jenkins account or browser session. The enrollment token must not be supplied in the URL, query string, or JSON body. Requests use the configured Jenkins controller HTTPS URL; the endpoint enforces a bounded JSON body and rejects unknown or malformed required fields.

Example body:

```json
{
  "name": "worker-17",
  "hostname": "worker-17.example.net",
  "os": "linux",
  "architecture": "amd64",
  "labels": ["gpu", "build-linux"],
  "executors": 2,
  "facts": {
    "image": "ci-worker:2026.12"
  }
}
```

The path pool ID, bearer token, and syntactically valid JSON object are required. `name`, `hostname`, `os`, `architecture`, `labels`, `executors`, and `facts` are optional; when neither name nor hostname is present, the server generates a unique pool-based name. Name resolution uses requested name, hostname, then generated name. The machine's executor value overrides the pool default. The response work directory is selected from the pool's Linux or Windows setting according to the reported OS. Label values are normalized, deduplicated, and combined with pool and admission labels and OS/architecture labels.

### Successful response

- `201 Created`: a new agent was added.
- `200 OK`: an existing pool-owned agent was refreshed or moved.

```json
{
  "name": "worker-17",
  "secret": "<agent-connection-secret>",
  "controllerUrl": "https://jenkins.example.net/",
  "webSocket": true,
  "workDirectory": "/home/jenkins/agent",
  "labels": ["build-linux", "gpu", "os-linux", "arch-amd64"]
}
```

The returned secret is the normal Jenkins inbound agent connection secret and is distinct from the enrollment token. Responses and logs must not include the enrollment token. The client uses the returned agent name, secret, controller URL, WebSocket setting, and work directory to start the standard Jenkins agent client.

### Error response

Errors are JSON and do not include submitted secrets:

```json
{
  "code": "POOL_CAPACITY_EXCEEDED",
  "message": "The agent pool has reached its configured capacity.",
  "requestId": "<correlation-id>"
}
```

| HTTP | `code` examples | Meaning |
|---:|---|---|
| 400 | `INVALID_REQUEST`, `INVALID_AGENT_NAME` | Malformed, incomplete, or out-of-policy input; no token use or slot consumed. |
| 401 | `INVALID_TOKEN`, `EXPIRED_TOKEN`, `REVOKED_TOKEN`, `WRONG_POOL` | Token unknown, expired, revoked, or scoped to another pool. |
| 403 | `ADMISSION_REFUSED` | Admission explicitly denied the machine. |
| 409 | `TOKEN_EXHAUSTED`, `POOL_CAPACITY_EXCEEDED`, `NAME_COLLISION` | Token uses exhausted, pool ceiling reached, or resolved name belongs to a non-pool node. |
| 503 | `ADMISSION_UNAVAILABLE` | A required hook could not be reached and policy refuses; service unavailable. |
| 404 | `FEATURE_DISABLED`, `POOL_NOT_FOUND` | Feature is disabled or route/pool is unavailable; do not reveal token data. |

The implementation may return a less specific message for authentication failures to limit token-state disclosure, but it must return the required machine-readable failure class and must never accept an invalid token.

### Concurrency and idempotent identity

Concurrent requests may complete in parallel through parsing and admission. Before committing, the service atomically revalidates token state and node ownership, enforces both token-use and pool capacity limits, and updates the normal Jenkins node. Re-enrollment of an existing pool-owned node does not consume an additional pool slot and preserves its Jenkins history. A successful re-enrollment still consumes one token use. A manual node name collision is refused without changing that node.

## Authenticated Jenkins API

The UI uses the same Stapler-bound feature objects and authorization service. Read operations are available through Jenkins' standard `api/json` export mechanism:

- `GET /agentPools/api/json`: visible pool summaries for an `Overall/Read` user. Fields: pool ID/name, description, offered labels, online agents, ceiling, executor utilization.
- `GET /agentPools/{poolId}/api/json`: public pool summary and (when requested via Jenkins `tree`/depth selection) detailed agents, activity, and bootstrap data, filtered by caller permission.
- Maintainer-only fields and operations: token prefix/note/creator/times/use count/revocation state; bootstrap default token value; detailed activity; pool configuration and agent management. No API read returns a previously created raw token.
- Token creation returns the generated token exactly once in its successful response. Revoke, remove-agent, disconnect-agent, maintainer-editable settings, token, and hook-test actions require an authenticated user with pool-management permission and POST semantics.
- Pool creation/deletion and maximum-agent ceiling changes are administrator-only. Every mutation re-checks field-level permission server-side even if the UI hides the action.

Use the shared Jenkins API authentication and crumb behavior for management calls. The anonymous crumb exclusion applies only to the machine enrollment POST route.

## CLI

Implement the following Jenkins `CLICommand` operations. They use the authenticated CLI principal and perform the same pool/administrator checks as the corresponding UI action.

| Command | Minimum arguments/options | Output |
|---|---|---|
| `agent-pool-list` | optional `-format table|json` (default `table`) | Visible pool summaries only. |
| `agent-pool-token-create` | `POOL`, `-note NOTE`, `-ttl 1h|24h|7d`, `-max-uses N` | Full secret once on stdout; metadata to stderr or structured response. No zero/non-expiring TTL. |
| `agent-pool-token-revoke` | `POOL`, `TOKEN_ID` | Revocation result; never prints token secret. |
| `agent-pool-agent-remove` | `POOL`, `AGENT_NAME` | Removal result; refuses if the node is not a member of the named pool. |

Invalid input, missing permission, and missing resources return non-zero CLI status with a useful message on stderr. CLI token creation accepts only the permitted TTLs and cannot set maximum uses above the pool ceiling.

## Admission hook request and response

The configured hook receives a JSON POST containing pool ID/name, token note, and the bounded machine enrollment fields. If configured, the shared secret is sent in a dedicated header. Redirects are followed subject to the redirect credential rules in the implementation plan. Timeout is 10 seconds.

Allow response:

```json
{
  "allow": true,
  "labels": ["inventory-approved"]
}
```

Deny response:

```json
{
  "allow": false,
  "reason": "Machine is not in the approved inventory."
}
```

Non-success, timeout, redirect, and unreadable-response behavior follows the pool's unreachable-hook policy; default is refuse. An explicit `allow: false` always refuses. The hook-test operation is authenticated to pool maintainers and returns status, headers, and body to that caller for the submitted sample request.
