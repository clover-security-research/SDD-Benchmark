# Contract: Provider-facing inbound endpoints

Mounted by the plugin only when a provider and inbound domain are configured; otherwise they do not exist (404). Both are unauthenticated at the session level and CSRF-exempt; authenticity comes solely from signature verification. Both are rate limited and respond after recording and enqueueing.

## POST /api/inboundEmail.ses
Body: SNS JSON (`Content-Type` text/plain or application/json).

| Message `Type` | Behavior |
|---|---|
| `SubscriptionConfirmation` | Verify signature; `SigningCertURL` and `SubscribeURL` must be https on an allowed SNS host pattern (all AWS partitions, plus operator override); `TopicArn` account must be authorized. Then GET `SubscribeURL` with the filtering fetch. |
| `Notification` | Verify signature and authorized account/topic. Message is an SES receipt: inline `content` or S3 action (bucket/key). Record one `InboundEmail` per recipient, enqueue. |
| `UnsubscribeConfirmation` | Verify, log, ignore. |

Responses: `200 {}` accepted (also for duplicates); `401` bad signature, unauthorized account or disallowed host (no outbound request made, nothing stored); `404` provider not SES; `413` body over limit; `400` malformed.

## POST /api/inboundEmail.mailgun
Body: multipart/form-data or urlencoded (Mailgun routes "forward" or stored-message notification) with `timestamp`, `token`, `signature`, `recipient`, `sender`, `subject`, `message-url` (stored) or `body-mime`.

Verification: `HMAC_SHA256(signingKey, timestamp + token) == signature` (constant time); `|now - timestamp| <= 24h`; token not seen before (Redis NX, 24 h TTL).

Responses: `200 {}` accepted; `406` per Mailgun convention is NOT used (it would drop silently); `401` invalid signature, stale timestamp or replayed token; `404` provider not Mailgun.

## Outbound requests made on behalf of these endpoints
| Purpose | Allowed destinations | Credentials |
|---|---|---|
| SNS certificate, subscription confirm | allowed SNS host pattern only | none |
| SES large message | configured S3 bucket via SDK | AWS credentials of the instance |
| Mailgun stored message | `*.mailgun.net` or operator-listed hosts | Basic `api:<key>` |
| Linked images | public hosts; private only if `ALLOWED_PRIVATE_IP_ADDRESSES` and not cloud | none |
