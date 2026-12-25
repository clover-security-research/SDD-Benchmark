# Contract: Delivery receiver

`POST <JENKINS_URL>/webhook/<hook-id>/`

Called by senders (GitHub, GitLab, Bitbucket Cloud, internal tools). No Jenkins login, no CSRF
crumb. Any Jenkins credentials sent with the request are ignored. Requirements: FR-019–FR-025,
FR-031, FR-053.

## Request

| Part | Rule |
|---|---|
| Method | `POST` only |
| Path | `<hook-id>` = 32 lowercase hex characters |
| Body | JSON, or `application/x-www-form-urlencoded` with a `payload` field containing JSON; at most 5 MB (5,242,880 bytes) |
| Query string | optional; only names the hook allows become build parameters (or `callback_url`); never carries the secret |

### Proof of the secret (exactly one form per preset)

| Preset | Header | Value |
|---|---|---|
| GitHub | `X-Hub-Signature-256` | `sha256=` + lowercase or uppercase hex of HMAC-SHA256(secret, raw body) |
| Bitbucket Cloud | `X-Hub-Signature` | `sha256=` + hex of HMAC-SHA256(secret, raw body) |
| GitLab | `X-Gitlab-Token` | the secret |
| Generic | `X-Jenkins-Signature` | `sha256=` + hex of HMAC-SHA256(secret, raw body) |

### Other headers read

| Preset | Event | Delivery ID |
|---|---|---|
| GitHub | `X-GitHub-Event` | `X-GitHub-Delivery` |
| GitLab | `X-Gitlab-Event` | `X-Gitlab-Event-UUID` |
| Bitbucket Cloud | `X-Event-Key` | `X-Request-UUID` |
| Generic | body field `event` (default `trigger`) | `X-Jenkins-Delivery` |

A delivery ID is used only if it matches `^[A-Za-z0-9._:-]{1,128}$`; otherwise Jenkins generates
one.

## Responses

All responses: `Content-Type: application/json;charset=UTF-8`, `X-Content-Type-Options: nosniff`,
`Cache-Control: no-store`. Error bodies are constant and never describe the hook.

| Status | When | Body | Recorded |
|---|---|---|---|
| `202 Accepted` | authenticated; includes disabled hook and duplicate | `{"delivery":"<id>"}` | delivery (`disabled`, `duplicate`, or accepted for processing) |
| `403 Forbidden` | proof missing or wrong (enabled or disabled hook alike) | `{"error":"forbidden"}` | minimal `rejected` record |
| `404 Not Found` | unknown or malformed hook ID; feature switched off | `{"error":"not found"}` | nothing |
| `405 Method Not Allowed` | known hook, method other than `POST` (`Allow: POST`) | `{"error":"method not allowed"}` | nothing |
| `413 Content Too Large` | body over 5 MB | `{"error":"payload too large"}` | nothing |
| `503 Service Unavailable` | authenticated, but backlog full or the delivery could not be stored (`Retry-After: 30`) | `{"error":"busy"}` | nothing; the delivery ID is not claimed |

Guarantees:

- `202` is sent after the delivery is stored durably and before filtering or scheduling.
- The time and content of a `403` do not depend on how close the supplied value was.
- Two authenticated requests with the same delivery ID for the same hook, in any interleaving,
  start at most one set of builds; the other is recorded as `duplicate`. IDs are remembered for
  at least 30 days.
- The outcome of processing (`triggered`, `filtered`, `failed`) is not in the response; it is on
  the Deliveries tab and, if requested, in the callback ([callback.md](callback.md)).
