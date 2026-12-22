# Contract: Inbound Webhook Endpoint

**Consumers**: GitHub, GitLab, Bitbucket Cloud, internal tools (Generic preset).
**Implements**: FR-015 … FR-020, FR-024, FR-026, FR-036, FR-037; edge cases on size, backlog, delivery ID.

## Request

```text
POST {JENKINS_ROOT_URL}webhook/{hookId}/[?{name}={value}&…]
```

- No Jenkins authentication and no CSRF crumb. The hook secret is the credential.
- `hookId`: 32 lowercase hex characters.
- `Content-Type`:
  - `application/json` (any charset): the body is JSON.
  - `application/x-www-form-urlencoded`: the body must contain `payload=<url-encoded JSON>` (GitHub "form" content type). The signature is computed over the **raw form-encoded body**.
  - Anything else: the body is still signature-checked. If it is valid, the delivery is recorded with outcome `error` "unsupported content type".
- Body ≤ 5 MB (5,242,880 bytes).

### Authentication per preset

| Preset | Header | Value |
|---|---|---|
| GitHub | `X-Hub-Signature-256` | `sha256=` + lowercase hex HMAC-SHA256(secret, raw body) |
| Bitbucket Cloud | `X-Hub-Signature` | `sha256=` + lowercase hex HMAC-SHA256(secret, raw body) |
| GitLab | `X-Gitlab-Token` | the secret, verbatim |
| Generic | `X-Jenkins-Signature` | `sha256=` + lowercase hex HMAC-SHA256(secret, raw body) |

- The hex comparison is case-insensitive, and all comparisons are constant-time.
- A `token` query parameter is never accepted as a credential (US9-3).

### Event / delivery ID / ref per preset

| Preset | Event | Delivery ID | Ref |
|---|---|---|---|
| GitHub | `X-GitHub-Event` | `X-GitHub-Delivery` | `$.ref` |
| GitLab | `X-Gitlab-Event` | `X-Gitlab-Event-UUID` | MR: `$.object_attributes.target_branch`; else `$.ref` |
| Bitbucket Cloud | `X-Event-Key` | `X-Request-UUID` | `$.push.changes[0].new.name` |
| Generic | body `$.event` (string), default `trigger` | `X-Jenkins-Delivery` | `$.ref` |

- A provider delivery ID is used only if it matches `^[A-Za-z0-9._-]{1,128}$`. Otherwise Jenkins generates a UUID and keeps the provider value for display.

### Query string

- Only names in the hook's `allowedUrlParameters` are applied, and they override body mappings.
- `callback_url` is reserved. It is considered only as a callback destination candidate, and only if it is in `allowedUrlParameters`.
- Every other name is ignored and recorded as "not allowed for this hook".
- `token` is always stored redacted.

## Responses

Processing order: hook lookup → size → signature → disabled → duplicate claim → persist → enqueue.

| Situation | Status | Body (`application/json`) | Recorded |
|---|---|---|---|
| Feature disabled (`jenkins.webhooks.enabled=false`) or unknown `hookId` | `404` | standard Jenkins 404 page / empty | no |
| Method other than `POST` on a known hook | `405` (`Allow: POST`) | — | no |
| `Content-Length` > 5 MB, or the stream exceeds 5 MB | `413` | `{"error":"payload too large"}` | no |
| Missing or wrong signature/token | `403` | `{"error":"invalid signature"}` | `RejectedRequestRecord` (no body, no headers) |
| Valid signature, hook disabled | `202` | `{"delivery":"<id>","status":"disabled"}` | `disabled` |
| Valid signature, delivery ID already in retained history (including in-flight) | `202` | `{"delivery":"<id>","status":"duplicate"}` | `duplicate` → original |
| Valid signature, backlog full (10,000) | `503` (`Retry-After: 30`) | `{"error":"backlog full"}` | no (claim rolled back) |
| Valid signature, accepted | `202` | `{"delivery":"<id>"}` | `received`, later `triggered`, `filtered` or `error` |

- The `202` is sent **before** filtering, mapping and scheduling (FR-018).
- Responses never include the secret, job names or build links.

## Examples

Generic delivery (matches the example rendered on the hook page, FR-006):

```sh
BODY='{"event":"deploy","ref":"refs/heads/main","service":"web","callback_url":"https://deploy.orbis.internal/api/requests/8812/result"}'
SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$SECRET" | sed 's/^.* //')
curl -sS -X POST "$JENKINS_URL/webhook/$HOOK_ID/?ENV=prod-eu" \
  -H 'Content-Type: application/json' \
  -H "X-Jenkins-Delivery: portal-8812" \
  -H "X-Jenkins-Signature: sha256=$SIG" \
  --data-binary "$BODY"
# → HTTP/1.1 202  {"delivery":"portal-8812"}
```
