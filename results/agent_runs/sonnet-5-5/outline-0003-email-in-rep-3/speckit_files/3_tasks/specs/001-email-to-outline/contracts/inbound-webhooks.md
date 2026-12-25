# Contract: Inbound provider endpoints

Registered by the plugin only when the provider and domain are configured; otherwise 404. Mounted outside authenticated API middleware, with `rateLimiter`.

## POST `/api/inbound-email.ses`

Body: SNS JSON (`Content-Type: text/plain` or `application/json`), max 256 KB.

| Type | Behaviour |
|---|---|
| `SubscriptionConfirmation` | Verify signature and topic allow-list, then GET `SubscribeURL` (host must pass cert-host rule). 200. |
| `Notification` | Verify signature, cert host, topic ARN. Enqueue `ProcessInboundEmailTask`. 200 immediately. |
| `UnsubscribeConfirmation` | Verified, ignored, 200. |

Failure: 401 with empty body for any authenticity failure; nothing fetched or stored. Malformed JSON: 400.

## POST `/api/inbound-email.mailgun`

Body: Mailgun route/webhook payload (`multipart/form-data` or JSON) with `signature.timestamp`, `signature.token`, `signature.signature`.

Accepted when HMAC-SHA256(signingKey, timestamp+token) matches, timestamp ≤ 24 h old, token unseen. Enqueue and return 200. Failure: 406/401 empty body.

## Task payload (queue, not HTTP)

`{ provider, providerMessageId, requestId, source: { inline?: base64 ref | s3: {bucket,key} | url } }`. Large inline content is stored by reference, not in Redis, when over the queue size cap. Readers must stay compatible with in-flight payloads across deploys.
