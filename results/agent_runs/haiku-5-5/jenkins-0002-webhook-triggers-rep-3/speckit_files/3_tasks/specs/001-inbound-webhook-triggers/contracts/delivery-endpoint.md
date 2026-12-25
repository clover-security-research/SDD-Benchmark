# Contract: Delivery endpoint

The public interface senders call. Implemented by `jenkins.webhook.WebhookReceiver`
(an `UnprotectedRootAction`, research R4). Related: [data-model.md](../data-model.md) §5,
[research.md](../research.md) R6, R7, R9.

## Request

```text
POST {JENKINS_URL}/webhook-trigger/{hookId}[?param=value&...]
Content-Type: application/json            (or application/x-www-form-urlencoded with a JSON `payload` field, GitHub only)
```

- `{hookId}`: the hook's 32-character lowercase hex identifier, shown on the hook page.
- Query parameters: passed to builds as build parameters. A query parameter overrides a mapped value of
  the same name (FR-029). The query parameter `callback_url`, if present, is the callback target (FR-041).
- No user sign-in is required. The secret is the only credential (FR-022).
- Crumb (CSRF) checks do not apply to this path (R5).

### Authentication headers, per preset

| Preset | Header(s) the sender must send | Verified as |
|---|---|---|
| GitHub | `X-Hub-Signature-256: sha256=<hex HMAC-SHA256 of raw body>`, `X-GitHub-Event`, `X-GitHub-Delivery` | constant-time HMAC compare |
| GitLab | `X-Gitlab-Token: <secret>`, `X-Gitlab-Event`, `X-Gitlab-Event-UUID` | constant-time compare of the secret |
| Bitbucket Cloud | `X-Hub-Signature: sha256=<hex HMAC-SHA256 of raw body>`, `X-Event-Key`, `X-Request-UUID` | constant-time HMAC compare |
| Generic | `X-Jenkins-Signature: sha256=<hex HMAC-SHA256 of raw body>`, `X-Jenkins-Delivery` (optional), body `event` (optional, default `trigger`) | constant-time HMAC compare |

The HMAC covers the raw body bytes only (FR-014). Query parameters are not covered (known limitation, spec Assumptions).

## Responses

| Status | When | Stored? | Starts builds? | Body |
|---|---|---|---|---|
| `202 Accepted` | Authenticated and stored, queued for processing (FR-016). Also used for `DISABLED` and `DUPLICATE` outcomes and for a body that is not JSON (edge cases). | Yes | Only if processing triggers builds | JSON `{"deliveryId": "<senderDeliveryId>", "outcome": "accepted"}` |
| `403 Forbidden` | Missing or wrong secret for the preset (FR-020). | Yes, as `REJECTED` (secret not revealed) | No | Plain text `forbidden` |
| `404 Not Found` | Unknown hook identifier (FR-019), or the feature is disabled globally (R20). | No | No | Plain text `not found` |
| `413 Payload Too Large` | Body larger than 5 MB (FR-021). Checked before storage. | No | No | Plain text |
| `503 Service Unavailable` | Dispatch queue full (FR-062). The record written for this attempt is removed. | No | No | Plain text. Sender should retry. |
| `405 Method Not Allowed` | Any method other than POST. | No | No | - |

### Notes on the answers

- `202` means "stored and will be processed". It does not mean a build started. The outcome of processing
  is shown in the Deliveries tab and the API (contract: [management-interfaces.md](management-interfaces.md)).
- The sender's delivery identifier is echoed in the `202` body so the sender can match it against its log.
- A duplicate of a stored or in-flight delivery is `202` with the stored record recording `DUPLICATE`
  (FR-031). Returning `202` stops the sender from retrying indefinitely.
- Malformed JSON with a valid secret is `202`. The record keeps the body as received and says
  "body could not be read" (spec edge case).
- Source address recorded: the TCP peer address (`request.getRemoteAddr()`). Proxy headers are not
  trusted, because the core has no trusted-proxy setting. The Assumptions section of the spec does not
  cover this, so the decision is recorded here.

## Stability

This is a public contract. Changes to the paths, headers, status codes or the `202` body are breaking
changes for every sender and need a migration note in the release notes.
