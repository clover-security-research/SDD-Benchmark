# Contract: Enrollment endpoint

Spec: FR-023 to FR-041. Limits: [research.md](../research.md) R7. Processing model: research R5.

## Request

```http
POST <root-url>/agent-pools/<pool>/enroll
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "build-17",
  "hostname": "build-17.example.internal",
  "os": "linux",
  "arch": "amd64",
  "java": "21.0.5",
  "labels": ["docker", "cuda12"],
  "executors": 2,
  "facts": { "image": "ami-0abc", "zone": "eu-west-1b" }
}
```

- Every body field is optional; `{}` is a valid body. Unknown fields are ignored.
- No Jenkins user, session, API token or crumb is needed, and any that are sent are ignored: the request is
  authorised by the enrollment token alone and can do nothing but enroll in `<pool>`.
- Only the unprefixed path is open. `/manage/agent-pools/<pool>/enroll` is not an enrollment endpoint.
- Methods other than `POST` answer `405`.

## Processing order

1. Feature enabled, otherwise `404` (no JSON contract: the endpoint does not exist).
2. Token check, before the body is read: pool exists, token belongs to it, not revoked, not expired → else `401`.
3. Controller root URL configured → else `503 not_configured`.
4. Body: size, JSON, field validation → else `400`.
5. Token uses left → else `409 token_exhausted`.
6. Name resolved and classified ([data-model.md](../data-model.md#name-classification-computed-in-the-reserve-and-commit-steps)) → `409 name_unavailable`.
7. Ceiling, for new agents and moves → `409 pool_full`.
8. Reservation taken (steps 5–8 are atomic).
9. Admission hook, if configured ([admission-hook.md](./admission-hook.md)) → `403` / `503`.
10. Commit: token and pool re-checked (`401` if the token was revoked or expired, or the pool deleted,
    meanwhile); node created or refreshed; token use +1; Activity entry written.

A request refused at any step leaves no agent, no token use and no reserved capacity.

## Success: `200`

```json
{
  "name": "build-17",
  "secret": "5f1c…(64 hex)",
  "url": "https://ci.example.com/",
  "webSocket": true,
  "workDir": "/home/jenkins/agent"
}
```

- `url` is the configured root URL (`JenkinsLocationConfiguration`), never taken from the request.
- `secret` is valid only for the agent `name` under its current pool membership.
- `workDir` is the pool's remote root directory (the Windows default when `os` is `windows`).
- Headers: `Content-Type: application/json;charset=UTF-8`, `Cache-Control: no-store`.
- The agent then starts with:
  `java -jar agent.jar -url <url> -name <name> -secret <secret> -webSocket -workDir <workDir>`.

## Errors

Body: `{ "error": "<code>", "message": "<text>" }`, always with `Cache-Control: no-store`.

| Status | `error` | When |
|---|---|---|
| 400 | `invalid_request` | wrong content type, body over 64 KiB, not a JSON object, a field of the wrong type or outside its limits, `name` unusable after normalisation |
| 401 | `invalid_token` | missing/malformed `Authorization`; unknown pool; unknown, other-pool, revoked or expired token. One fixed message; `WWW-Authenticate: Bearer` |
| 403 | `hook_denied` | hook answered `allow: false`; `message` is the hook's sanitised `reason` |
| 409 | `token_exhausted` | the token's maximum enrollments is reached (counting in-flight ones) |
| 409 | `pool_full` | a new agent or a move would exceed the ceiling (counting in-flight ones) |
| 409 | `name_unavailable` | the name belongs to a node outside the pool, to another pool that has not released it, is reserved, or clashes with a label the pool may not offer. One fixed message |
| 503 | `hook_unavailable` | hook unreachable/malformed and the pool refuses in that case; or too many hook calls in flight |
| 503 | `not_configured` | the controller root URL is not configured |

Messages never name or describe other pools, tokens or nodes.

## Guarantees

- **Idempotent by name**: repeating a request that resolves to an agent of the same pool returns the same
  `name` and `secret` and refreshes labels, executors and membership details. Each success costs one token use.
- **Exact limits**: for any number of simultaneous requests, agents in the pool ≤ ceiling and token uses ≤
  maximum at every instant.
- **Independence**: a request never waits for another request's hook call.
- **No disclosure**: no response reveals whether a pool or a token exists, or anything about a node that is
  not an agent of the token's pool.
- **A running agent is not disturbed** by a new enrollment for its name.

## Contract tests (integration, `test/`)

One test per row of the error table; success with `{}`; success with every field; anonymous caller without
Overall/Read on a secured instance; request carrying a session cookie of an administrator behaves the same;
crumb not required with CSRF protection on; 50 parallel requests with a single-use token → exactly one `200`;
300 parallel requests with ceiling 30 and 25 agents → exactly five `200`; name of a manual agent, a cloud
agent, `built-in`, and another pool's agent → `409` and the node's config and secret unchanged; returned
values start a real `agent.jar` over WebSocket and run a Freestyle and a Pipeline build.
