# Contract: Inbound Provider Webhook

**Feature**: [spec.md](../spec.md) | **Research**: [research.md](../research.md#inbound-mail-providers)

Single ingress endpoint for the configured provider. The endpoint acknowledges quickly and processes asynchronously (FR-042).

## Endpoint

`POST /api/inboundEmail.receive`

- Unauthenticated by design; trust comes from the provider signature (FR-033).
- Only the provider named by `INBOUND_EMAIL_PROVIDER` is accepted. Other providers' payloads get `404`.
- Requires a body parser that accepts `text/plain` (SNS) and `multipart/form-data` (Mailgun), and keeps the raw body for signature verification.
- Not subject to CSRF. Rate limiting is not applied (see research.md, Rate limits).

## Ingress flow

1. Verify the signature. On failure return `401`. Nothing is enqueued and nothing is logged with body contents.
2. Map the payload to a normalized `InboundEnvelope` (see below). Unknown or non-mail notifications return `200` and are dropped.
3. Enqueue `ProcessInboundEmailTask` with the envelope and a job id derived from the provider's notification id. Scheduling failures are non-fatal to the provider: log and return `503` so the provider retries.
4. Return `200` with `{ "success": true }`.

## Normalized envelope (internal)

```ts
interface InboundEnvelope {
  provider: "ses" | "mailgun";
  providerMessageId: string | null;
  /** Local recipients from the provider, each already matched to this instance's inbound domain. */
  recipients: string[];
  /** Where to read the raw MIME from. */
  source:
    | { kind: "s3"; bucket: string; key: string }
    | { kind: "url"; url: string };
  /** Provider verdicts when the provider supplies them; otherwise absent. */
  mailChecks?: { spf: MailCheck; dkim: MailCheck; dmarc: MailCheck };
}

type MailCheck = "pass" | "fail" | "none" | "unknown";
```

`ProcessInboundEmailTask` reads the raw bytes from `source` (limit 25 MB, enforced while reading, research.md), parses them, and processes each recipient separately (spec Edge Cases, "Multiple recipients").

## SES signature rules

- Message types: `Notification`, `SubscriptionConfirmation`, `UnsubscribeConfirmation`.
- `SigningCertURL` must be `https`, host matching `^sns\.[a-z0-9-]+\.amazonaws\.com(\.cn)?$`. Other hosts are rejected.
- Signature is verified over SNS's canonical string for the message type, using `SignatureVersion` 1 (SHA-1) or 2 (SHA-256).
- `SubscriptionConfirmation`: fetch `SubscribeURL` only if its host passes the same SNS host rule; return `200`.
- `Notification`: the S3 object reference comes from the SES receipt action in the message body. The bucket must equal `SES_INBOUND_BUCKET` and the key must be under the configured prefix.

## Mailgun signature rules

- Fields: `signature.timestamp`, `signature.token`, `signature.signature`, all from the webhook form.
- `signature` must equal `HMAC-SHA256(MAILGUN_SIGNING_KEY, timestamp + token)` as lowercase hex, compared with `safeEqual` from `server/utils/crypto`.
- Reject when `|now - timestamp| > 300` seconds.
- Replay: `SET inbound-email:mailgun:<token> 1 NX EX 900` on `Redis.ephemeralClient`. If the key already exists, return `200` without enqueueing (the message was already accepted).
- Raw MIME: `message-url` must be `https` on the Mailgun API host allowlist (`api.mailgun.net`, `api.eu.mailgun.net`). Downloaded with basic auth (`api:<MAILGUN_API_KEY>`) by the task.

## Responses

| Status | When | Provider behavior expected |
|---|---|---|
| 200 | Accepted, duplicate replay, or non-mail notification | No retry |
| 401 | Signature missing, invalid, or stale | No retry (misconfiguration) |
| 404 | Provider not configured, or payload for another provider | No retry |
| 503 | Enqueue failed | Provider retries |

Bodies are short and generic (for example `{ "success": true }` or `"Invalid signature"`). Error bodies never echo the payload.

## Processing outcomes recorded (not HTTP)

Processing outcomes are stored in `InboundMessage.outcome`, not returned to the provider (see spec FR-029). Permanent outcomes do not throw; transient errors throw so the task retries (up to 3 retries after the first attempt).

## Size and time limits

- Raw MIME above 25 MB: recorded as `failed` with "Message is larger than 25 MB", not downloaded beyond the limit.
- Reading stops at the limit while streaming, not after buffering the whole body (AGENTS.md, untrusted import limits).
- Processing timeout per task run is set by the queue job options; a timed-out run is retried.
