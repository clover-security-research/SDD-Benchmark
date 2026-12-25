# Contract: Enrollment endpoint

## Request

```http
POST /agent-pools/<pool>/enroll
Authorization: Bearer <token>
Content-Type: application/json
```

```json
{
  "name": "build-17",
  "hostname": "build-17.example.com",
  "os": "linux",
  "arch": "x86_64",
  "java": "21.0.5",
  "labels": ["cuda12"],
  "executors": 2,
  "facts": {"image": "gpu-2026-12"}
}
```

All fields are optional and unknown fields are ignored. `facts` values are strings. A wrong type is a 400. No session, user or crumb is used, and a session cookie is ignored. Only `POST` is accepted (405 otherwise).

## Success: 200

```json
{
  "name": "build-17",
  "secret": "<64 hex characters>",
  "url": "https://jenkins.example.com/",
  "webSocket": true,
  "workDir": "/home/jenkins/agent",
  "labels": ["cuda12", "gpu", "linux"],
  "droppedLabels": ["release-signing"]
}
```

`labels` is informative; `droppedLabels` is required by FR-033. The response has `Cache-Control: no-store`. The secret replaces every earlier one for this agent.

## Errors

```json
{"error": "name_conflict", "message": "This agent name is not available."}
```

| Status | `error` | Meaning | Client should |
|---|---|---|---|
| 400 | `invalid_request` | Malformed JSON, wrong type, over a field limit, executors outside 1–128, unusable name | Fix |
| 401 | `unauthorized` | Unknown, expired, revoked or wrong-pool token, or unknown pool; identical in every case | Use saved details |
| 403 | `refused_by_hook` | `message` holds the hook's reason, at most 500 characters | Use saved details |
| 409 | `pool_full` | Ceiling reached and the agent is new to the pool | Use saved details |
| 409 | `token_used_up` | No use left | Use saved details |
| 409 | `name_conflict` | Name taken, connected, equal to a label, or a move is not permitted; the message never says which | Retry with delay |
| 413 | `too_large` | Body over 64 KB | Fix |
| 429 | `throttled` | Too many failed attempts from this address; includes `Retry-After` | Retry with delay |
| 500 | `internal_error` | Could not save; nothing was created and the use was given back | Retry with delay |
| 503 | `hook_unavailable` | No valid hook answer, destination not approved, or too many waiting | Retry with delay |
| 503 | `controller_url_missing` | The Jenkins URL is not configured | Tell the administrator |

Every response other than 200 means nothing was created or changed. Authentication is checked before the size and content of the body.

## Connecting afterwards

Unchanged inbound WebSocket protocol:

```sh
java -jar agent.jar -url <url> -name <name> -secret @<file> -webSocket -workDir <workDir>
```
