# Contract: Provider Webhooks

Mounted at `/email/inbound`. No session, cookies or CSRF token; the provider's signature is the only authentication. Only the configured provider's route responds. The other, or both when the feature is off, return `404`.

Checks run in the order given in [research.md](../research.md) R3 and R4. Nothing is stored, queued or requested before they pass, except the signing certificate from a validated AWS host.

## `POST /email/inbound/ses`

Body: SNS JSON envelope, sent as `text/plain`, at most 1 MB.

| Case | Response | Effect |
|------|----------|--------|
| Valid `SubscriptionConfirmation` | 200 | subscription confirmed |
| Valid `Notification`, SES type `Received` | 200 | one row per entry in `receipt.recipients` |
| Valid, other type, or `UnsubscribeConfirmation` | 200 | ignored and logged |
| Malformed | 400 | none |
| Wrong account, host, signature or age | 403 | none, no outbound request to a supplied address |
| Too large | 413 | none |
| Could not record or schedule | 503 | SNS retries |

Used fields: `mail.messageId`, `mail.source`, `mail.headers`, `mail.headersTruncated`, `receipt.recipients`, `receipt.*Verdict`, `receipt.action`, `content`. Recipients come only from `receipt.recipients`, never from `To` or `mail.destination`.

## `POST /email/inbound/mailgun`

Body: form fields from `store(notify=…)`, url-encoded or multipart, at most 10 MB. Multipart files are refused.

| Case | Response | Effect |
|------|----------|--------|
| Valid | 200 | one row for `recipient` |
| Exact redelivery | 200 | no second result |
| Bad signature, too old, token reused with other content | 406 | none; Mailgun stops retrying |
| Missing `message-url`, or host not allowed | 406 | none; an operator-facing error is logged |
| Too large | 413 | none |
| Could not record or schedule | 503 | Mailgun retries |

Used fields: `timestamp`, `token`, `signature`, `recipient`, `sender`, `message-url`, `message-headers`. Body fields are ignored; the raw message is fetched instead.

## Recipient resolution

1. Lowercase the local part, except the page id after `+`. The domain must equal `INBOUND_EMAIL_DOMAIN`.
2. Matches `^reply-[a-z2-7]{52}$` (after lowercasing) and has a valid code: thread reply.
3. Otherwise the text before the first `+` is looked up in `email_addresses`, including retired ones.
4. No match: acknowledge, count, store nothing.

A `200` does not depend on whether the address or sender exists, so the endpoint reveals nothing.
