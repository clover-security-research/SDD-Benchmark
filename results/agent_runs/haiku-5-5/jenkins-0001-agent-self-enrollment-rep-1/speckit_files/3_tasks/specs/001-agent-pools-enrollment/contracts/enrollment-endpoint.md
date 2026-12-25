# Contract: Enrollment Endpoint

**Feature**: `001-agent-pools-enrollment` | **Covers**: FR-016 to FR-031, FR-051, FR-055 | **Data model**: [data-model.md](../data-model.md)

## Request

```http
POST {jenkinsRootUrl}/agent-enroll/{pool} HTTP/1.1
Authorization: Bearer <token value>
Content-Type: application/json
Accept: application/json
```

- `{pool}` is the pool name. Path segments are matched exactly; an unknown pool returns `unauthorized` (not `not_found`), so pool names cannot be probed without a valid token.
- No Jenkins user account, session cookie or crumb is needed (FR-017). The `CrumbExclusion` for this path covers the POST.
- Only the `Authorization: Bearer` form is accepted. Any other credential form is ignored and the request is refused as `unauthorized`.

### Body

```json
{
  "name": "build-17",
  "hostname": "build-17.internal",
  "os": "linux",
  "arch": "amd64",
  "javaVersion": "21.0.4",
  "labels": ["docker", "cuda12"],
  "executors": 2,
  "facts": { "image": "ubuntu-24.04-ci-2026-12", "cloud": "aws" }
}
```

| Field | Type | Required | Rules |
|---|---|---|---|
| `name` | string | no | Normalised per FR-021 (invalid characters become `-`). |
| `hostname` | string | no | Used as machine identity (R17) and as the name when `name` is absent. |
| `os` | string | no | `linux`, `windows`, `mac` or another value. Used as a label and to choose the default remote directory. |
| `arch` | string | no | Used as a label. |
| `javaVersion` | string | no | Stored in facts. |
| `labels` | array of string | no | Each passes R13. Any invalid label refuses the whole request (FR-028). |
| `executors` | integer | no | 1–64 (R19). Defaults to the pool's `executorsPerAgent` (FR-029). |
| `facts` | object | no | String values only. Keys matching `secret`, `token` or `password` (case-insensitive) are dropped and not stored. |

Request size limit: 64 KB. Larger bodies are refused as `invalid_request`.

## Success response

HTTP `200 OK`

```json
{
  "agentName": "build-17",
  "secret": "<connection secret>",
  "jenkinsUrl": "https://ci.example.com/",
  "webSocket": true,
  "workDir": "/home/jenkins/agent",
  "outcome": "RETURNED"
}
```

- `outcome` is `CREATED` (new agent), `RETURNED` (existing agent of the same pool, FR-023) or `MOVED` (agent moved from another pool, FR-026).
- The response is `Cache-Control: no-store`. It is returned only to the caller that presented the token (FR-022).
- `secret` is returned only when the agent name is a pool agent of this pool or a newly created name (R3).

## Error response

Any non-2xx response has this body:

```json
{
  "error": "conflict",
  "message": "The pool is at its agent ceiling (30).",
  "retryable": false
}
```

| `error` code | HTTP status | When |
|---|---|---|
| `unauthorized` | 401 | Token unknown, expired, revoked, from another pool, or the pool does not exist. Token use exhausted for a different machine is `conflict` (below). |
| `forbidden` | 403 | Admission hook answered deny. `message` is the hook's reason, or a generic message when none was given. |
| `conflict` | 409 | Pool at ceiling for a new machine (FR-019); token used up for a different machine (A-7); name owned by a non-pool node (FR-024, message does not name the node); agent with the resolved name is online for a different machine (FR-025, A-5). |
| `invalid_request` | 400 | Malformed JSON, invalid label, executors out of range, oversized body (FR-028). This code is an addition to the four codes in FR-030. |
| `service_unavailable` | 503 | Hook unreachable, errored or unparseable, and the pool's setting is refuse (FR-036). `retryable` is `true`. |
| not found | 404 | Feature disabled by `jenkins.agentpools.enabled=false` (FR-054). No other information is returned. |
| method not allowed | 405 | Any method other than `POST`. |

The `message` never includes a token value, a connection secret, another pool's name, or the name of a non-pool node (FR-024).

## Behaviour notes

- Enrollment of a machine with a valid token and no hook completes in under 500 ms for 95% of requests (SC-004).
- The admission hook is called outside the pool lock (R6). A slow hook never delays other enrollments.
- Labels are refreshed on each successful enrollment (FR-027). Labels from an earlier enrollment that are not in the new union are removed from the agent.
- A re-enrollment with the same token by the same machine does not consume a token use (FR-020, A-6).
- Each attempt, successful or refused, writes one activity entry (FR-045). Refusals record the reason code only.

## Example: refused

```http
HTTP/1.1 409 Conflict
Content-Type: application/json

{"error":"conflict","message":"A node with this name is not a member of the pool.","retryable":false}
```

## Example shell usage

```sh
curl --fail-with-body -sS \
  -H "Authorization: Bearer $POOL_TOKEN" \
  -H "Content-Type: application/json" \
  --data-binary @enroll.json \
  "$JENKINS_URL/agent-enroll/$POOL_NAME"
```

`enroll.json` is built by the machine's bootstrap script. The token is passed in a header, never in the URL, so it does not appear in access logs.
