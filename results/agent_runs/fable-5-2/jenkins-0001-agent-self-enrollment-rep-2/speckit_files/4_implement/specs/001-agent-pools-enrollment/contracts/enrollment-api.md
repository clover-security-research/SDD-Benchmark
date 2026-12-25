# Contract: Enrollment endpoint

Covers FR-022 to FR-035. Consumers: boot scripts and, later, agent launchers.

## Request

```text
POST <controller>/agent-pools/<pool>/enroll
Authorization: Bearer <token>
Content-Type: application/json
```

- No Jenkins account, session cookie or crumb is needed. Any that are sent are ignored.
- The token is accepted **only** in the `Authorization` header.
- Body: a JSON object, at most 16 KB. All members are optional.

| Member | Type | Limits |
|---|---|---|
| `name` | string | ≤ 255 chars |
| `hostname` | string | ≤ 255 chars |
| `os` | string | ≤ 64 chars (e.g. `linux`, `windows`, `darwin`) |
| `arch` | string | ≤ 64 chars (e.g. `amd64`, `arm64`) |
| `javaVersion` | string | ≤ 64 chars |
| `labels` | array of strings | ≤ 32 items, each ≤ 64 chars |
| `executors` | integer | ≥ 1 |
| `facts` | object, string values | ≤ 32 entries; key ≤ 64, value ≤ 256 chars |

Unknown members are ignored. A member of the wrong type is a bad request.

## Processing order

1. Request size and shape → `400`.
2. Pool exists; token belongs to it, is not revoked, not expired, has uses left → otherwise `401`.
3. Controller address configured and a transport available → otherwise `503`.
4. Capacity (a returning agent of the same pool needs no free place) → otherwise `409`.
5. Admission hook, if configured → `403` / `503`.
6. Name resolution and availability → `400` / `409`.
7. Create or update the agent, count one token use, record Activity → `200`.

Nothing is created, changed or consumed unless step 7 completes.

## Success — `200 OK`

```text
Content-Type: application/json
Cache-Control: no-store
```

```json
{
  "agentName": "gpu-node-17",
  "secret": "<inbound agent secret>",
  "url": "https://jenkins.example.com/",
  "transport": "websocket",
  "workDir": "/home/jenkins/agent"
}
```

| Member | Meaning |
|---|---|
| `agentName` | name to start the agent with (may differ from the requested name after normalisation) |
| `secret` | the agent's connection secret |
| `url` | the controller's configured address |
| `transport` | `websocket` or `tcp` |
| `workDir` | the agent's working directory |

## Refusals

```json
{ "error": "<code>", "message": "<human-readable text>" }
```

| Status | `error` | When |
|---|---|---|
| 400 | `invalid_request` | body too large, not JSON, wrong types, limits exceeded |
| 400 | `invalid_name` | resolved name empty, reserved or too long after normalisation |
| 401 | `unauthorized` | unknown pool; unknown, wrong-pool, expired or revoked token; missing header. Always the same body, with `WWW-Authenticate: Bearer` |
| 403 | `hook_denied` | the hook refused; `message` carries the hook's reason (plain text, truncated) |
| 409 | `pool_full` | the pool is at its ceiling |
| 409 | `token_exhausted` | the token's maximum number of enrollments is reached |
| 409 | `name_unavailable` | the name is in use, belongs to a node the token may not take, is connected, or collides with a label the pool may not offer. One code for all of these; no detail about the other node is given |
| 503 | `hook_unavailable` | hook unreachable or timed out and the pool refuses in that case |
| 503 | `hook_invalid_response` | hook answered without a well-formed decision |
| 503 | `controller_url_not_configured` | the controller's address is not set, or no inbound transport is enabled |
| 503 | `busy` | too many hook calls in flight; sent with `Retry-After` |

Guarantees:

- `401` responses are identical for every cause.
- No response contains a token value, another node's secret or another node's configuration.
- `message` text is for people; clients act on `error`.
- When the feature is switched off the address does not exist.

## Client behaviour expected by the snippets

- Retry `409 pool_full`, `503` and network failures with back-off; do not retry `400`, `401`, `403`.
- Supply `name` when hostnames are not unique.
- Start the agent with `-url <url> -name <agentName> -secret <secret> -workDir <workDir>` and `-webSocket` when
  `transport` is `websocket`.
