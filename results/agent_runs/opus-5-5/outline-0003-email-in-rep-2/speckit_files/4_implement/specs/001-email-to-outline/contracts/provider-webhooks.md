# Contract: Inbound Provider Webhooks

**Feature**: `001-email-to-outline` | Implemented in `plugins/inbound-email/server/api/inboundEmail.ts` | Research: R3–R7

Both endpoints: no session, no CSRF, raw body kept (`.webhooks` suffix), per-IP rate limit, verification **before** reading any field other than the ones needed to verify, no message content fetched on the request path, response within one database round trip. Only registered when `INBOUND_EMAIL_PROVIDER` matches.

---

## `POST /api/inboundEmail.ses.webhooks` (Amazon SNS → Outline)

**Request**: `Content-Type: text/plain; charset=UTF-8`, header `x-amz-sns-message-type`, body = SNS JSON envelope.

**Verification order** (each failure → `400`, nothing fetched, log `{ reason }`):

1. Body parses as JSON; `Type` ∈ `Notification` | `SubscriptionConfirmation` | `UnsubscribeConfirmation`; header type equals `Type`.
2. `TopicArn` ∈ `INBOUND_EMAIL_SES_TOPIC_ARNS` (exact string match). ARN partition `aws` | `aws-us-gov` | `aws-cn`.
3. `SigningCertURL`: `https`, host `sns.<region>.amazonaws.com` (`.com.cn` for `aws-cn`), region equals ARN region, no userinfo/port, path ends with `.pem`; or exactly the origin in `INBOUND_EMAIL_SNS_TEST_ENDPOINT` when set.
4. Certificate fetched (filtered fetch, 5 s, 64 KB, cached) and valid now; signature over the canonical string verifies (`SignatureVersion` `1` → SHA1withRSA, `2` → SHA256withRSA).
5. `Timestamp` within 1 hour of now.

**Subscription confirmation**: after verification, `SubscribeURL` must be `https://sns.<region>.amazonaws.com[.cn]/?Action=ConfirmSubscription&TopicArn=<same allowed ARN>&Token=…` → GET via filtered fetch → `200`. `UnsubscribeConfirmation` → logged, `200`, no action.

**Notification**: `Message` is the SES receipt JSON.

```jsonc
{
  "notificationType": "Received",
  "mail": { "messageId": "…", "source": "envelope@sender.example", "timestamp": "…", "commonHeaders": { "from": ["…"], "messageId": "<…>", "subject": "…" }, "headers": [ … ] },
  "receipt": {
    "recipients": ["operations-k7q2m9x4tr@in.example.com", "reply+…@in.example.com"],
    "spfVerdict": { "status": "PASS" }, "dkimVerdict": { "status": "PASS" }, "dmarcVerdict": { "status": "PASS" },
    "action": { "type": "SNS", "encoding": "BASE64" } | { "type": "S3", "bucketName": "…", "objectKey": "…" }
  },
  "content": "base64… (only for SNS action)"
}
```

- `notificationType !== "Received"` → `200`, ignored.
- S3 action: `bucketName === INBOUND_EMAIL_SES_BUCKET` and `objectKey` starts with `INBOUND_EMAIL_SES_KEY_PREFIX` (if set), else `400`.
- SNS action with `content`: stored to Outline private storage as `{ type: "inline", key }` during intake (≤ 150 KB by SES limits; anything larger → `400`).
- For each recipient whose domain equals `INBOUND_EMAIL_DOMAIN` (case-insensitive): resolve address/thread → team; insert `inbound_messages` (`ON CONFLICT DO NOTHING`); schedule processing after commit. Recipients on other domains are ignored.

**Responses**: `200 { success: true }` for accepted/ignored notifications; `400` for verification failures; `503` if the database is unavailable (SNS retries).

---

## `POST /api/inboundEmail.mailgun.webhooks` (Mailgun route `store(notify=…)` or `forward(…)`)

**Request**: `multipart/form-data` or `application/x-www-form-urlencoded`. Fields used: `timestamp`, `token`, `signature`, `recipient`, `sender`, `From`, `Message-Id`, `subject`, `X-Mailgun-Spf`, `X-Mailgun-Dkim-Check-Result`, `message-url` and/or `body-mime`.

**Verification order**:

1. `timestamp`, `token`, `signature` present → else `406`.
2. `now − 24 h ≤ timestamp ≤ now + 5 min` → else `406`.
3. `safeEqual(hex(HMAC-SHA256(INBOUND_EMAIL_MAILGUN_WEBHOOK_SIGNING_KEY, timestamp + token)), signature)` → else `406`.
4. `SET NX` token on `Redis.defaultClient` (TTL 24 h 10 min) → already used: `406`; Redis error: `503`.

(Mailgun treats `406` as "do not retry".)

**Message location**:

- `message-url`: `https`, no userinfo, default port, host matches `^[a-z0-9-]+\.api\.mailgun\.net$` / `^api(\.eu)?\.mailgun\.net$` **or** is listed in `INBOUND_EMAIL_MAILGUN_STORAGE_HOSTS`; otherwise `406`. The API key is attached only for Mailgun hosts. Stored as `{ type: "mailgun", url }`.
- `body-mime`: stored to Outline private storage as `{ type: "inline", key }`, rejected with `406` above `INBOUND_EMAIL_MAX_MESSAGE_SIZE`.

**Processing**: same per-recipient fan-out as SES (`recipient` may be comma-separated). `providerDeliveryId` = storage key from `message-url`, or `sha256(token)` for `body-mime`.

**Responses**: `200 { success: true }`; `406` rejected; `503` transient.

---

## Common: provider interface (internal)

```ts
interface InboundProvider {
  /** Provider identifier stored on InboundMessage.provider. */
  id: "ses" | "mailgun";
  /** Opens a byte stream of the raw RFC 5322 message for a stored source location. */
  openRawMessage(location: SourceLocation, signal: AbortSignal): Promise<Readable>;
}
```

Registered by the plugin with `InboundEmailHelper.registerProvider`, used by `ProcessInboundMessageTask` in core.
