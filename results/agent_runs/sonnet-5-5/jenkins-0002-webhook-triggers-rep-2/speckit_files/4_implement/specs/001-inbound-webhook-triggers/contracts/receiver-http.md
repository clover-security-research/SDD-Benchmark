# Contract: Receiving endpoint

`POST /webhook/<hookId>/[?<param>=<value>&...]`

No session, no crumb. The secret is the credential. Any other method returns `405`.

## Request

- Body: `application/json`, or GitHub's `application/x-www-form-urlencoded` with a `payload=` field. At most 5 MB.
- Query-string parameters become build parameters and take precedence over mapped ones. They are not covered by the signature.

| Preset | Signature header | Event header | Delivery-ID header |
|---|---|---|---|
| GitHub | `X-Hub-Signature-256: sha256=<hex HMAC-SHA256(secret, raw body)>` | `X-GitHub-Event` | `X-GitHub-Delivery` |
| Bitbucket Cloud | `X-Hub-Signature: sha256=<hex HMAC>` | `X-Event-Key` | `X-Request-UUID` |
| GitLab | `X-Gitlab-Token: <secret>` | `X-Gitlab-Event` | `X-Gitlab-Event-UUID` |
| Generic | `X-Jenkins-Signature: sha256=<hex HMAC>` | body field `event` (default `trigger`) | `X-Jenkins-Delivery` |

The delivery ID is generated when its header is absent. Comparison is constant-time. A malformed header gives `403`.

## Responses

| Status | When | Body |
|---|---|---|
| `202` | Accepted, including a disabled hook | `{"delivery":"<id>"}` |
| `403` | Missing, malformed or wrong secret | empty |
| `404` | Unknown hook ID, or the feature is switched off | empty |
| `413` | Body > 5 MB | empty |
| `503` | Queue full | empty, with `Retry-After` |

Nothing about jobs or users is disclosed. A `202` means only "accepted".

## Processing outcomes (visible in Deliveries, not to the sender)

`triggered`, `filtered` (with reason), `duplicate`, `disabled`, `rejected`, `interrupted`.
