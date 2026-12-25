# Contract: Inbound Provider Webhooks

**Feature**: [spec.md](../spec.md) | **Data model**: [data-model.md](../data-model.md) | **Research**: R1, R2, R10, R11

These are the HTTP endpoints that the configured mail provider calls. They are unauthenticated by session, and each one authenticates the request by provider signature. Both are mounted under `/api/` in `server/routes/api/inboundEmail/`, with raw body access so that signatures cover the exact bytes.

## Common behaviour

- **Availability**: If `INBOUND_EMAIL_PROVIDER` does not match the endpoint, or `INBOUND_EMAIL_DOMAIN` is unset, the endpoint responds `404`.
- **Verification first**: Signature and timestamp checks run before any database write or queue insert (FR-032, FR-033). Failure returns `401` with a generic body and stores nothing.
- **Acknowledgement**: Once the row is stored and the task scheduled, the endpoint returns `200` with an empty body. It does not wait for parsing, storage or fetches (FR-034).
- **Retries by provider**: A `5xx` response causes the provider to retry. Server-side errors before storage return `503` so that the provider retries. Errors after storage are recorded on the row and never cause a non-2xx response.
- **Logging**: Log the provider, the endpoint, the outcome and the provider message id. Do not log bodies, headers with signatures, or keys (sensitive-data rule).

## POST `/api/inboundEmail.ses`

Receives Amazon SNS HTTPS notifications for the SES receipt rule topic.

**Request headers**: `x-amz-sns-message-type` (`SubscriptionConfirmation`, `Notification` or `UnsubscribeConfirmation`), `x-amz-sns-message-id`, `Content-Type` (SNS sends `text/plain`).

**Request body**: JSON SNS envelope with `Type`, `MessageId`, `TopicArn`, `Message`, `Timestamp`, `SignatureVersion`, `Signature`, `SigningCertURL`, and for subscriptions `SubscribeURL` and `Token`.

**Handling**:

| Message type | Steps | Response |
|---|---|---|
| `SubscriptionConfirmation` | Verify signature. Check `SubscribeURL` host matches `^sns\.[a-z0-9-]+\.amazonaws\.com(\.cn)?$`. Fetch `SubscribeURL` with `server/utils/fetch.ts`. Log the outcome. | `200` when the subscription is confirmed (FR-032). `401` on signature failure. |
| `Notification` | Verify signature and `TopicArn` when `INBOUND_EMAIL_SES_TOPIC_ARN` is set. Parse `Message` (SES notification JSON). Store `InboundMessage` with `provider = ses`, `providerMessageId = mail.messageId`, `receivedAt = mail.timestamp`, `mailChecks` from `receipt.spfVerdict`, `dkimVerdict`, `dmarcVerdict`. If `content` is present (SES inline limit of 150 KB), write the raw MIME to private storage and set `originalKey` before commit. If the receipt action is S3, store `bucket` and `objectKey` in `details`; the task fetches the object. Schedule `ProcessInboundEmailTask`. | `200` (FR-034). |
| `UnsubscribeConfirmation` | Logged only. | `200`. |

**Signature verification**:
- `SigningCertURL` must match `^https://sns\.[a-z0-9-]+\.amazonaws\.com(\.cn)?/`. Otherwise `401` (spec assumption, provider-hosts-only rule).
- Build the canonical string from the fields for the message type (SNS documentation): `Message`, `MessageId`, `Subject` (if present), `Timestamp`, `TopicArn`, `Type`. For subscriptions, include `SubscribeURL` and `Token`.
- `SignatureVersion` `1` verifies with SHA1-RSA, `2` with SHA256-RSA, against the PEM certificate fetched from `SigningCertURL` (cached in memory per URL, size-bounded).

**Errors**: `400` for malformed JSON or unknown `x-amz-sns-message-type`. `401` for signature failure. `503` if storing the row fails transiently.

## POST `/api/inboundEmail.mailgun`

Receives Mailgun route forwards as `multipart/form-data`.

**Request fields used**:

| Field | Use |
|---|---|
| `timestamp` | Unix seconds. Reject if more than 24 hours old (FR-033). |
| `token` | Random per request. Stored in Redis with `SET NX` for 24 hours. A repeat is `401` (replay). |
| `signature` | HMAC-SHA256 hex of `timestamp + token` with `INBOUND_EMAIL_MAILGUN_SIGNING_KEY`. Compared with `safeEqual`. |
| `recipient` | Envelope recipient, routed by the task (address or reply). |
| `sender` | Envelope sender. |
| `from`, `subject`, `Message-Id` | Stored for the log; `Message-Id` is the provider message id. |
| `body-mime` | Full raw MIME (forward action). Present for messages within Mailgun's forward size. |
| `message-url` | Stored-message URL for larger messages. Fetched only from `api.mailgun.net`, `api.eu.mailgun.net` or hosts in `INBOUND_EMAIL_STORED_MESSAGE_HOSTS` (spec assumption). The API key is sent with basic auth `api:<key>` only to those hosts. |
| `message-headers` | JSON array of headers, used for `Auto-Submitted` checks and mail-check results. |

**Handling**: Verify signature and timestamp, then check the replay token. Write `body-mime` to private storage and set `originalKey` before commit. If only `message-url` is present, store it in `details.messageUrl` and let the task fetch it. Store one `InboundMessage` row with `provider = mailgun` and `providerMessageId = Message-Id`. Schedule `ProcessInboundEmailTask`. Return `200`.

**Errors**: `400` for missing required fields. `401` for timestamp, signature or replay failure. `503` for transient storage errors.

## Task input (internal, not HTTP)

`ProcessInboundEmailTask` receives `{ inboundMessageId: string }` only. The task reads the raw MIME from `originalKey`, or fetches it from the S3 object or Mailgun `message-url` named in `details`. The Bull job payload stays small and never includes a body.

## Tests

- Unit tests per provider module (`server/inbound/providers/*.test.ts`) with signed fixtures for valid, tampered, stale and replayed requests.
- Route tests (`server/routes/api/inboundEmail/inboundEmail.test.ts`) asserting that a failed signature stores no row and schedules no task (spec User Story 5, AC4).
- Mailgun replay test using the Redis ephemeral client mock under `__mocks__`.
