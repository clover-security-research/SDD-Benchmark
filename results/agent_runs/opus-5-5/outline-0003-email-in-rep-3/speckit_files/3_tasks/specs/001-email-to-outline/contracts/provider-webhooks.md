# Contract: Inbound provider webhooks

Both endpoints are unauthenticated (no session, no CSRF), mounted by the `inbound-email` plugin under the API router, and only registered when the matching provider is configured. They never return details about workspaces, collections or users. They acknowledge quickly and enqueue `ProcessInboundEmailTask` (see [processing.md](./processing.md)).

---

## `POST /api/inboundEmail.ses`

Receives Amazon SNS messages for an SES receipt rule with an **S3 action** and an SNS topic notification.

**Request**: SNS JSON body (`Content-Type: text/plain; charset=UTF-8`), max 256 KB. Headers `x-amz-sns-message-type`, `x-amz-sns-topic-arn` are informative only; the signed body is authoritative.

**Verification order (all before any outbound fetch except step 2's certificate)**

1. Parse JSON. `Type ∈ {SubscriptionConfirmation, Notification, UnsubscribeConfirmation}`; otherwise `400`.
2. Parse `TopicArn` = `arn:(aws|aws-cn|aws-us-gov):sns:<region>:<account12>:<topic>`. `<account>:<topic>` must be in `INBOUND_EMAIL_SES_ALLOWED_TOPICS`. Otherwise `403`, nothing fetched (US6-2).
3. `SigningCertURL` must be `https:`, default port, host matching `^sns\.[a-z0-9-]+\.amazonaws\.com(\.cn)?$`, path ending `.pem`; or have the exact origin of `INBOUND_EMAIL_SES_SNS_ENDPOINT` when set. Otherwise `403`.
4. Fetch certificate (filtering agent, 5 s timeout, 16 KB cap, cached 24 h) and verify `Signature` over the canonical string for the type (SignatureVersion `1` = SHA1withRSA, `2` = SHA256withRSA). Failure → `403`.
5. `SubscriptionConfirmation`: `SubscribeURL` must satisfy the host rule in step 3 and carry `TopicArn` equal to the verified one; then `GET` it. Respond `200`.
6. `Notification`: `Message` is SES JSON with `notificationType = "Received"`, `receipt.action.type = "S3"`. Extract `mail.messageId`, `mail.source`, `receipt.recipients[]`, `receipt.spfVerdict.status`, `dkimVerdict.status`, `dmarcVerdict.status`, `action.bucketName`, `action.objectKey`, `mail.timestamp`. Enqueue task. Respond `200`.

**Responses**: `200` (accepted / confirmed / ignored type), `400` malformed, `403` rejected trust. No body details.

---

## `POST /api/inboundEmail.mailgun`

Receives Mailgun `store(notify=…)` route notifications.

**Request**: `application/x-www-form-urlencoded` or `multipart/form-data` (no files expected; any file parts are discarded unread), max 1 MB.

**Required fields**: `timestamp`, `token`, `signature`, `message-url`, `recipient`, `sender`, `Message-Id`, `X-Mailgun-Spf`, `X-Mailgun-Dkim-Check-Result`.

**Verification**

1. `signature` == hex `HMAC-SHA256(MAILGUN_WEBHOOK_SIGNING_KEY, timestamp + token)` (constant-time compare). Else `401`.
2. `|now - timestamp| ≤ 86400 s`. Else `401` (expired).
3. `SET inbound:mg:tok:<sha256(token)> 1 NX EX 86400` on `Redis.ephemeralClient`; if not set → `406` (replay; Mailgun does not retry 406) (US6-3).
4. `message-url` parsed: `https:`, default port, host matches `^[a-z0-9-]+\.api(\.eu)?\.mailgun\.net$` or equals a host in `INBOUND_EMAIL_MAILGUN_STORAGE_HOSTS`. Otherwise the message is accepted (`200`) but recorded as Failed `storage_not_allowed` and nothing is fetched (US6-4).
5. Enqueue task. Respond `200`.

**Responses**: `200`, `401`, `406`. No body details.

---

## Outbound fetch of stored messages

| Provider | Source | Credential | Rules |
|---|---|---|---|
| SES | S3 `GetObject(bucket, key)` with inbound S3 client | `INBOUND_EMAIL_SES_S3_*` or default chain | `bucket` exactly equals a configured bucket; `key` starts with configured prefix; no `..`; `ContentLength ≤ max` before reading; streamed with byte cap |
| Mailgun | `GET message-url`, `Accept: message/rfc822` | `Basic api:<MAILGUN_API_KEY>` for Mailgun hosts; per-host key for declared hosts | HTTPS only; host allow-list; `redirect: "manual"` (3xx → Failed); filtering agent; 30 s timeout; streamed with byte cap |
