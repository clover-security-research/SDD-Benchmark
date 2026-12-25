# Contract: Delivery receiver

`POST /webhook/<hook-id>/[?<param>=<value>&...]` — no login, no crumb.

| Preset | Secret header | Event header | Delivery ID header |
|---|---|---|---|
| GitHub | `X-Hub-Signature-256: sha256=<hex HMAC-SHA256(raw body)>` | `X-GitHub-Event` | `X-GitHub-Delivery` |
| Bitbucket Cloud | `X-Hub-Signature: sha256=<hex HMAC-SHA256(raw body)>` | `X-Event-Key` | `X-Request-UUID` |
| GitLab | `X-Gitlab-Token: <secret>` | `X-Gitlab-Event` | `X-Gitlab-Event-UUID` |
| Generic | `X-Jenkins-Signature: sha256=<hex HMAC-SHA256(raw body)>` | body `event` (default `trigger`) | `X-Jenkins-Delivery` |

Body: JSON, or GitHub `application/x-www-form-urlencoded` with `payload=<json>`. Max 5 MB. A missing delivery ID is generated.

| Status | When | Recorded as |
|---|---|---|
| 202 `{"delivery":"<id>"}` | authenticated and stored (including filtered, duplicate, disabled, error found later) | per processing outcome |
| 403 | missing/invalid secret (enabled or disabled hook) | `rejected` (metadata only) |
| 404 | unknown hook ID | nothing |
| 405 | not POST | nothing |
| 413 | body > 5 MB | nothing |
| 503 + `Retry-After` | backlog of 10,000 full | nothing |

Invalid body JSON, or a missing event header on a forge preset, is answered 202 and recorded as `error` with a reason. Responses never echo secrets. Per-request parameters from the query string override mapped values.
