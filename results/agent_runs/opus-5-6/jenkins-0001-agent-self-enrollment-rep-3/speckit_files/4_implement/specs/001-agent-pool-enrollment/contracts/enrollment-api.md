# Contract: Machine Endpoints

These need no Jenkins user, session or crumb. Any Jenkins identity on the request is ignored.

## `POST /agent-pools/<pool>/enroll`

```http
Authorization: Bearer <enrollment token>
Content-Type: application/json
```

```json
{
  "name": "build-17",
  "hostname": "build-17.example.com",
  "os": "linux",
  "arch": "amd64",
  "java": "21.0.5",
  "labels": ["cuda12"],
  "executors": 2,
  "facts": { "image": "helix-2026-12" }
}
```

All fields are optional; the body must be a JSON object. Unknown fields are ignored and not forwarded to the hook.

| Field | Rule |
|---|---|
| `name`, `hostname`, `os`, `arch`, `java` | String, ≤ 255 characters |
| `labels` | ≤ 100 strings; unusable values are dropped, not refused |
| `executors` | Integer ≥ 1; reduced to the pool maximum |
| `facts` | ≤ 50 entries; values are strings, numbers or booleans |
| Whole body | ≤ 64 KB, nesting ≤ 8 |

### 200

```json
{
  "name": "build-17",
  "secret": "<64 hex characters>",
  "url": "https://jenkins.example.com/",
  "webSocket": true,
  "workDir": "/home/jenkins/agent"
}
```

`Cache-Control: no-store`. A create, return and move all look the same. `workDir` uses the Windows value when `os` is `windows` (any case).

### Refusals

`{"error": "<code>", "message": "…"}`

| Status | `error` | Retry? |
|---|---|---|
| 400 | `invalid_request` | No |
| 400 | `invalid_name` (empty, reserved, too long) | No |
| 401 | `unauthorized` | No, needs another token |
| 403 | `name_not_allowed` | No |
| 403 | `denied_by_hook` (message contains the hook's reason) | No |
| 409 | `pool_full` | Yes |
| 409 | `token_used_up` | Yes, slowly |
| 409 | `agent_online` | Yes |
| 413 | `request_too_large` | No |
| 429 | `too_many_attempts` | Yes, see `Retry-After` |
| 500 | `internal_error` (could not be saved; nothing has changed) | Yes |
| 503 | `hook_failed` | Yes |
| 503 | `controller_not_ready` | Yes |
| 503 | `root_url_not_configured` | After an administrator acts |
| 503 | `busy` | Yes, see `Retry-After` |

- 401 has the same status, body and headers for an unknown, expired or revoked token, another pool's token, and an unknown pool.
- `name_not_allowed` does not say which rule applied. The reason is in Activity.
- 429 is returned only when the token is invalid.

### Order

1. Declared size → token → actual size.
2. Body types and limits.
3. Name.
4. Pool capacity, then token uses; both are reserved.
5. Hook.
6. Pool, token, name and labels again; then save.

## `POST /agent-pools/<pool>/check-connection`

Tells a machine whether its saved connection details still work (R8). It changes nothing.

Headers as above, with the **connection secret** as the bearer value. Body: `{"name": "build-17"}`.

| Status | Meaning |
|---|---|
| 204 | The secret is current for that agent in that pool |
| 401 | It is not; body as for `enroll` |
| 400, 413, 429, 503 | As for `enroll` |

## `GET /agent-pools/windows-service-wrapper`

The WinSW executable bundled with Jenkins. Public and identical for everyone.

## Connection

The machine connects with the returned values, unchanged from other inbound agents:

```text
java -jar agent.jar -url <url> -name <name> -secret @<file> -webSocket -workDir <workDir>
```
