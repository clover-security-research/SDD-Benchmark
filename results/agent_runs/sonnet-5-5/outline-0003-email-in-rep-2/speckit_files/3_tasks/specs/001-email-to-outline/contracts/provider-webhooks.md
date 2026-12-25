# Contract: Provider webhooks

Both routes are mounted by the plugin under the API router, with no cookie or API-key authentication (the request signature is the credential) and are rate limited per IP. Both respond within the request, after verification and enqueue only. Bodies are capped (default 10 MB for SES SNS, 50 MB for Mailgun forward) while streaming.

## `POST /api/inboundEmail.ses`
Content type `text/plain` or `application/json` (SNS), header `x-amz-sns-message-type`.

| Type | Behavior |
|------|----------|
| `SubscriptionConfirmation` | Verify per research R3; then GET `SubscribeURL`. Otherwise 200 with no effect (ignored). |
| `Notification` | Verify signature version 1 or 2; `SigningCertURL` host must be genuine SNS; `TopicArn` ∈ `INBOUND_EMAIL_SES_TOPIC_ARNS`. Payload is the SES receipt JSON, either with embedded `content` (base64 MIME) or an S3 action pointing at the object. Enqueue `ProcessInboundMessageTask`. |
| `UnsubscribeConfirmation` / other | 200, ignored. |

Failure: invalid signature, bad certificate host, unauthorized topic, malformed body → `401`/`400`, nothing stored or queued.

## `POST /api/inboundEmail.mailgun`
Content type `multipart/form-data` (forward) or `application/x-www-form-urlencoded` (stored).

Required: `timestamp`, `token`, `signature`. Valid iff `HMAC_SHA256(signingKey, timestamp+token) == signature`, `|now - timestamp| ≤ 24 h`, and `token` unseen within 24 h. Fields used: `recipient`, `sender`, `from`, `subject`, `Message-Id`, `body-mime` (raw message) or `message-url` (fetched per research R5), `X-Mailgun-Spf`/`dkim` results for mail checks.

Failure: `406` (Mailgun does not retry on 406) for bad signature or stale timestamp; `200` for a replayed token (no effect).

## Task contract: `ProcessInboundMessageTask`
Input: `{ provider, providerRequestId, raw | rawLocation, envelopeRecipients, receivedAt, checks }`. The task input only holds a location that already passed the host allow-list; the allow-list is re-checked in the task. Attempts: 3, exponential backoff. Retries are safe because of the (recipient, Message-ID) unique index.

## Environment (all optional; feature is off unless provider and domain are set)
`INBOUND_EMAIL_PROVIDER` (`ses|mailgun`), `INBOUND_EMAIL_DOMAIN`, `INBOUND_EMAIL_SES_TOPIC_ARNS`, `INBOUND_EMAIL_SES_ALLOW_TEST_CERT_HOSTS`, `INBOUND_EMAIL_MAILGUN_SIGNING_KEY`, `INBOUND_EMAIL_MAILGUN_API_KEY`, `INBOUND_EMAIL_MAILGUN_REGION`, `INBOUND_EMAIL_FETCH_ALLOWED_HOSTS`, `INBOUND_EMAIL_MAX_ATTACHMENTS`, `INBOUND_EMAIL_MAX_MESSAGE_SIZE`.
