# Contract: Provider Webhooks

Two unauthenticated HTTP endpoints, registered by `plugins/inbound-email` through `Hook.API`. They are the only way mail enters Outline. Field names that were marked **Verify** were checked against the providers' documentation during implementation. The results, including the points that could not be verified, are recorded in `research.md` R3, R5 and R6.

## Common behaviour

Checks run in this order. The first failure ends the request.

| # | Check | Failure response |
|---|-------|------------------|
| 1 | `INBOUND_EMAIL_DOMAIN` and `INBOUND_EMAIL_PROVIDER` are set and the provider matches this endpoint | 404 |
| 2 | IP rate limit (600 per minute) | 429 |
| 3 | Body no larger than 512 KB | 413 |
| 4 | Signature is valid (provider-specific) | 401, empty body |
| 5 | Timestamp is fresh (provider-specific) | 401, empty body |
| 6 | Retrieval locator is permitted (provider-specific) | 403, empty body |

After check 6 the request is genuine:

7. For each delivery recipient reported by the provider whose domain equals `INBOUND_EMAIL_DOMAIN` (FR-041; `To`, `Cc` and other headers are never used for routing):
   - Local part starts with `reply+`: verify the thread token. Invalid means skip this recipient silently.
   - Otherwise: split at the first `+`, look up the part before it in `collection_email_addresses`. Never existed means skip silently.
   - Apply the per-address rate limit. Over the limit means skip.
   - Insert an `inbound_messages` row. A unique-index conflict on `(provider, providerEventId, recipient)` means this is a duplicate: skip.
   - Schedule `ProcessInboundMessageTask` with the row id.
8. Respond `200` with an empty body. Duplicates and skipped recipients also get `200`, so the provider does not retry.
9. If a row cannot be written or the task cannot be queued, respond `500` so the provider retries.

The handler performs no outbound request except, for SES, fetching the signing certificate from a validated provider location and completing a validated subscription confirmation.

Nothing from a request that fails checks 1 to 6 is stored, fetched, queued or logged to a collection's delivery log (FR-037). Operational logs record the provider, the failed check and the request id only.

## `POST /api/inboundEmail.ses.webhooks`

**Request**: an Amazon SNS HTTPS delivery. `Content-Type: text/plain` (the default) or `application/json`, JSON body.

**SNS envelope fields used**: `Type`, `MessageId`, `TopicArn`, `Timestamp`, `Message`, `Subject`, `SignatureVersion`, `Signature`, `SigningCertURL`, and for confirmations `Token` and `SubscribeURL`.

**Check 4, signature**

- `SigningCertURL`: scheme `https`, default port, no user info, host matches `^sns\.[a-z0-9-]+\.amazonaws\.com(\.cn)?$`, path ends with `.pem`. Validated before any request. Fetched with redirects disabled. Cached in memory by URL.
- `SignatureVersion` is `1` (RSA-SHA1) or `2` (RSA-SHA256). Others are rejected.
- The signature is verified over the canonical string for the `Type`.
- `TopicArn` exactly equals an entry of `INBOUND_EMAIL_SES_TOPIC_ARNS`.

**Check 5, freshness**: `Timestamp` is within 2 hours and 5 minutes before now and at most 5 minutes after.

**By `Type`**

| `Type` | Behaviour |
|--------|-----------|
| `SubscriptionConfirmation` | `SubscribeURL` must be `https`, default port, host exactly `sns.<region>.amazonaws.com` (or `.com.cn`) with `<region>` taken from `TopicArn`. Then one `GET` with redirects disabled. Respond 200. Any mismatch: 403 and no request is made. |
| `UnsubscribeConfirmation` | Logged. Respond 200. No request is made. |
| `Notification` | `Message` is parsed as an SES receipt notification, below. |
| anything else | 400 |

**SES receipt notification fields used** (verified)

| Field | Use |
|-------|-----|
| `notificationType` | Must be `Received`. |
| `mail.messageId` | `providerRequestId`. |
| `mail.source` | `envelopeSender`. |
| `mail.commonHeaders.from`, `.subject`, `.messageId` | `fromAddress`, `subject`, `messageIdHeader`. |
| `receipt.recipients` | Delivery recipients. |
| `receipt.spfVerdict.status`, `receipt.dkimVerdict.status`, `receipt.dmarcVerdict.status`, `receipt.dmarcPolicy` | `authResults`, stored verbatim. Verdicts are `PASS`, `FAIL`, `GRAY` or `PROCESSING_FAILED`. `dmarcPolicy` is present only when DMARC fails. A `dmarcVerdict` of `GRAY` means the domain has no usable DMARC record. |
| `receipt.virusVerdict.status` | `FAIL` ends as `failed` with reason `virus`. |
| `receipt.action.type`, `.bucketName`, `.objectKey` | Retrieval locator. |

**Check 6, locator**: `receipt.action.type` is `S3`, `bucketName` equals `INBOUND_EMAIL_SES_BUCKET`, and `objectKey` starts with `INBOUND_EMAIL_SES_KEY_PREFIX` when that is set.

**`providerEventId`**: the SNS `MessageId`.

## `POST /api/inboundEmail.mailgun.webhooks`

**Request**: a Mailgun route `store(notify="…")` post. `Content-Type: application/x-www-form-urlencoded` or `multipart/form-data`. Uploaded files, if any, are ignored and removed by the existing multipart cleanup.

**Fields used** (verified, except the storage host names)

| Field | Use |
|-------|-----|
| `timestamp`, `token`, `signature` | Verification. |
| `recipient` | Delivery recipient. May hold several comma-separated addresses. |
| `sender` | `envelopeSender`. |
| `from` | `fromAddress` (parsed as an address list; exactly one mailbox is required). |
| `subject` | `subject`. |
| `Message-Id` header in `message-headers` (or a top-level `Message-Id` field when present) | `messageIdHeader`. |
| `message-url` | Retrieval locator. |
| `X-Mailgun-Spf` and `X-Mailgun-Dkim-Check-Result` headers in `message-headers` | `authResults`, stored verbatim. Present only when the domain's spam filter marks messages with headers. Mailgun reports no DMARC verdict, so DMARC is stored as `null`. |

**Check 4, signature**: `signature` equals the lowercase hex `HMAC-SHA256` of `timestamp + token` keyed with `INBOUND_EMAIL_MAILGUN_SIGNING_KEY`, compared in constant time. `timestamp` must be decimal digits and `token` at most 128 characters.

**Check 5, freshness**: `timestamp` is no more than 8 hours and 5 minutes old and no more than 5 minutes in the future.

**Check 6, locator**: `message-url` parses as a URL with scheme `https`, default port and no user info, and its host is `mailgun.net`, ends with `.mailgun.net`, or exactly equals an entry of `INBOUND_EMAIL_MAILGUN_ALLOWED_HOSTS`.

**`providerEventId`**: the `token`. A token that has been accepted is never processed again (unique index, with a Redis `SET NX` fast path that expires after the freshness window).

## Message retrieval (background task, not the request path)

Retrieval happens only after the sender has matched a workspace user.

| Provider | Source | Rules |
|----------|--------|-------|
| SES | `GetObject` on `{ bucket, key }` from the row | The bucket is compared with `INBOUND_EMAIL_SES_BUCKET` again. A dedicated S3 client for `INBOUND_EMAIL_SES_REGION` is used, never Outline's file storage client. |
| Mailgun | `GET` on `{ url }` from the row with `Accept: message/rfc2822` | The host is validated again. HTTP basic auth (user `api`) with `INBOUND_EMAIL_MAILGUN_API_KEY` is attached to this request only. Redirects are disabled and a 3xx response is a failure. Private addresses are allowed only for hosts listed by the operator. The response is JSON and the raw message is its `body-mime` string. |

Both stream the body and abort once `INBOUND_EMAIL_MAX_MESSAGE_SIZE` is exceeded. The outcome is then `failed` with reason `too_large`.

## Security test matrix

Each row must have an automated test that asserts no row, no job, no outbound request (except where stated) and no page or comment.

| Case | Expected |
|------|----------|
| Feature not configured | 404 |
| Mailgun post to the SES endpoint, and the reverse | 404 |
| SNS: `SigningCertURL` on another host, `http`, with user info, with a port, or not `.pem` | 401, certificate not fetched |
| SNS: valid signature from a topic that is not listed | 401 |
| SNS: body altered after signing | 401 |
| SNS: `Timestamp` older than the window | 401 |
| SNS: `SubscribeURL` on another host or in another region | 403, no request |
| SNS: same `MessageId` delivered twice | 200 twice, one row |
| SES: `bucketName` is not the configured bucket, or is Outline's upload bucket | 403 |
| Mailgun: wrong signature, missing fields | 401 |
| Mailgun: `timestamp` 9 hours old | 401 |
| Mailgun: same `token` twice | 200 twice, one row |
| Mailgun: `message-url` on another host, `http`, or with user info | 403, credential never sent |
| Mailgun: storage host responds with a redirect | task outcome `failed`, redirect not followed |
| Reply address with an invalid thread token | 200, no row |
| Local part that never existed | 200, no row |
