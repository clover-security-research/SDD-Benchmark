# Contract: Provider Webhooks

Both endpoints exist only when their provider is selected and fully configured. Paths end in `.webhooks`, so the raw body is retained by the existing parser rule.

## Shared interface

```ts
interface InboundEmailProvider {
  /** Matches INBOUND_EMAIL_PROVIDER. */
  id: "ses" | "mailgun";
  /** Fetches the raw message, enforcing the byte limit while reading. */
  fetchMessage(source: InboundEmailSource, maxBytes: number): Promise<Buffer>;
  /** Interprets the provider's own checks for the parsed message. */
  getChecks(source: InboundEmailSource, message: ParsedHeaders): InboundEmailChecks;
}
```

Webhooks call one core command, `inboundEmailReceiver`, with verified data: provider, request id, delivery keys, envelope recipients, envelope sender, and inline content or a location. It returns once rows are committed.

## `POST /api/ses.webhooks`

Amazon SNS JSON sent as `text/plain`; body limit 1 MB. Verified as in research R4.

| Case | Response |
| --- | --- |
| Verified `Notification`, recorded or already recorded | 200 |
| Verified `Notification` that is not a received email, or has no Outline recipient | 200, nothing stored |
| Verified `SubscriptionConfirmation` | 200 after confirming with Amazon; 502 if Amazon fails |
| Unlisted account, bad signature, bad certificate host, or too old | 401; nothing stored. Unlisted accounts and bad hosts cause no outbound request |
| Malformed | 400 |
| Rate limited / temporary failure | 429 / 5xx, so SNS retries |

Fields used: `receipt.recipients`, `receipt.{spf,dkim,dmarc}Verdict.status`, `receipt.action`, `mail.messageId`, `mail.source`, `mail.commonHeaders.from`, `content`.

## `POST /api/mailgun.webhooks`

Form data from a `store(notify=…)` route; body limit 30 MB. Verified as in research R5.

| Case | Response |
| --- | --- |
| Valid, recorded, or token already used | 200 |
| Valid, no Outline recipient | 200, nothing stored |
| Bad signature, or timestamp out of range | 406, which tells Mailgun not to retry |
| Rate limited / temporary failure | 429 / 5xx, so Mailgun retries for 8 hours |

Fields used: `timestamp`, `token`, `signature`, `recipient`, `sender`, `from`, `message-headers`, `message-url` or `body-mime`.

## Fetch rules

| Location | Allowed | Credentials | Private address |
| --- | --- | --- | --- |
| S3 bucket | In `SES_INBOUND_BUCKETS` | AWS | No |
| Mailgun API/storage host | HTTPS, fixed host list | Mailgun API key | No |
| Relay | Exact origin in `MAILGUN_STORAGE_ORIGINS` | None | Yes |
| Anything else | No request is made | — | — |

Redirects are errors in every case.

## Logging

Each notification and outcome logs provider, provider request id, `Message-ID`, row id and status. Never logged: bodies, recipient addresses, message URLs, image URLs, tokens or signatures.
