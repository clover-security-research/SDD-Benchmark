# Contract: Inbound Provider Webhooks

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Research**: R1, R2, R3

These endpoints receive notifications from the mail providers. They are called by Amazon SES (through SNS) and by Mailgun. They are not used by browsers, so they do not use the cookie or API-key authentication flow.

## Endpoints

| Method | Path | Provider | Body |
|--------|------|----------|------|
| POST | `/api/inboundEmails.mailgun.webhooks` | Mailgun route, forward action | `multipart/form-data` with `timestamp`, `token`, `signature`, `recipient`, `sender`, `from`, `subject`, `message-headers`, `body-mime` |
| POST | `/api/inboundEmails.ses.webhooks` | SNS topic subscription | `text/plain` JSON (SNS envelope) with `Type` of `Notification`, `SubscriptionConfirmation` or `UnsubscribeConfirmation` |

Both paths end in `.webhooks`, so the API uses its raw-body parser for them (R2).

Routes are registered only when `INBOUND_EMAIL_PROVIDER` selects the matching provider. An unselected provider returns `404`.

## Authentication

Each request is authenticated before any of its content is read, stored or processed (FR-032).

### Mailgun

1. The request must contain `timestamp`, `token` and `signature`. Missing fields return `401`.
2. `timestamp` must be within 24 hours of the server clock (FR-033). Older or future-dated beyond a 5-minute skew returns `406`.
3. `signature` must equal `HMAC-SHA256(INBOUND_EMAIL_MAILGUN_SIGNING_KEY, timestamp + token)` in hex, compared in constant time. Mismatch returns `401`.
4. `token` is recorded in Redis with `SET NX` and a 24-hour TTL. A second use returns `200` with no action (replay is treated as a duplicate delivery, FR-035).

### Amazon SES (SNS)

1. The SNS envelope is verified with the SNS signing rules: fields in the canonical order for the message `Type`, `SignatureVersion` 1 (SHA1) or 2 (SHA256), signature decoded from base64 and checked against the certificate at `SigningCertURL`.
2. `SigningCertURL` and `SubscribeURL` must use `https` and a host matching `sns.<region>.amazonaws.com`. Other hosts return `401`.
3. `Timestamp` must be within 24 hours (FR-033). Older returns `406`.
4. For `SubscriptionConfirmation`, the server fetches `SubscribeURL` (host rule applies) and returns `200`. This is the only outbound request in this flow.
5. For `Notification`, the `Message` JSON must contain `receipt.action` of type `S3` with `bucketName` equal to `INBOUND_EMAIL_SES_BUCKET` and an `objectKey`. Any other bucket returns `401`, so a validly signed notification from another SNS topic cannot read content from outside the operator's bucket.

## Responses

| Status | When | Body |
|--------|------|------|
| `200 OK` | Accepted, stored, enqueued, or duplicate of an already accepted message | JSON `{ "ok": true }` (Mailgun and SES) |
| `400 Bad Request` | Malformed body, missing required fields after authentication | JSON error via `ErrorPresenter` |
| `401 Unauthorized` | Authentication failed | Text `Invalid signature` (consistent with `validateWebhook`) |
| `404 Not Found` | Provider not configured or feature unavailable for the instance | Standard not-found |
| `406 Not Acceptable` | Notification older than 24 hours | Text `Notification expired` |
| `413 Payload Too Large` | Body exceeds the transport hard cap (set above `INBOUND_EMAIL_MAX_MESSAGE_SIZE` so authenticated messages can be read to completion); no authentication result is available, so nothing is logged | Text |
| `200 OK` (oversized) | Authenticated message whose raw content exceeds `INBOUND_EMAIL_MAX_MESSAGE_SIZE` | Recorded as `Failed` with reason "Message too large", no raw content stored; acknowledged so the provider does not retry (spec edge case: never silently truncated) |
| `503 Service Unavailable` | Storage or database unavailable | Retryable; the provider will redeliver |

`200` is returned for duplicates on purpose: providers retry on non-2xx responses, and a duplicate must not cause a second page or comment (FR-035).

## Side effects

For an accepted message, the handler does only the following, then acknowledges:

1. Persist the raw message to private storage (`inbound-emails/<id>.eml`).
2. Insert the `InboundMessage` row with outcome `Received` and `ON CONFLICT DO NOTHING` on `dedupeKey`. If the insert conflicts, the raw write is removed and the response is `200`.
3. Schedule `InboundEmailTask` after commit with `attempts: 4`. Scheduling is non-fatal: if the queue is unavailable, the row remains `Received` and the retry sweep schedules it later.

No page, comment, notification, or email is created in the request.

## Message classification

Recipient addresses determine the purpose:

| Recipient local part | Purpose | Resolution |
|----------------------|---------|------------|
| `<slug>-<token>@<domain>` | `new` | Token exact match on `collection_inbound_addresses` |
| `<slug>-<token>+<page>@<domain>` | `append` | Same, plus `<page>` as a 10-character URL id or full slug |
| `reply.<hex20>@<domain>` | `reply` | HMAC match to a comment thread (R8) |

Any other recipient is recorded as `Dropped` with reason "Unrecognized address" when the message is otherwise authenticated.

## Non-goals

- The webhook does not accept browser-originated calls and does not set cookies.
- The endpoint does not return page or comment identifiers; these are visible only through the delivery log and the confirmation email.
- No outbound call is made for Mailgun, and the SES fetch of the raw message happens in the worker, not in the request.
