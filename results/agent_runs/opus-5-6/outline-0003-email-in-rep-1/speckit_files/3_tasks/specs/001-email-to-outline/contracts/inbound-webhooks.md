# Contract: Receiving endpoints

Verification details are in [research.md](../research.md), R2 to R5.

| | `POST /email/inbound/ses` | `POST /email/inbound/mailgun` |
|---|---|---|
| Body | SNS JSON, any content type, up to 1 MB | Form data from `store(notify=...)`, up to 10 MB, no files |
| Authentication | SNS signature and listed topic | HMAC of `timestamp` and `token` |
| Used fields | `Type`, `MessageId`, `TopicArn`, `Timestamp`, `Message`, `Token` | `recipient`, `sender`, `message-url`, `timestamp`, `token`, `signature` |
| Recipients from | `receipt.recipients` (envelope, so blind copies work) | `recipient` |

Only the endpoint of the configured provider exists. The other, and both when the feature is not configured, return 404. Sessions and API keys are ignored.

## Responses

| Status | Meaning | Provider retries |
|---|---|---|
| 200 | Queued, already handled, or not for the inbound domain | No |
| 400 / 413 | Malformed or too large | SES no, Mailgun yes |
| 403 (SES) / 406 (Mailgun) | Not authentic, too old, unlisted topic, unlisted location or host, or a token reused with other content | No |
| 429 | Rate limit | Yes |
| 503 | Could not store or queue | Yes |

Bodies are empty or a fixed short text, and never say whether an address exists.

## Processing order

1. Rate limit, then body size.
2. Authenticate. Nothing is stored or requested before this, except the SNS certificate (research R2).
3. Check that the content location is allowed. Do not read it yet.
4. Claim the receipt in `inbound_deliveries`. A repeat stops here.
5. For SNS inline content, store the raw message.
6. Queue `ReceiveInboundDeliveryTask` and answer. If queueing fails, answer 503; the retry resumes the claimed row.

An SNS `SubscriptionConfirmation` stops after step 2 and makes the single confirm request.

## Settings

| Setting | Required | Meaning |
|---|---|---|
| `INBOUND_EMAIL_PROVIDER` | to enable | `ses` or `mailgun` |
| `INBOUND_EMAIL_DOMAIN` | to enable | Domain of all inbound addresses |
| `SES_SNS_TOPIC_ARNS` | for SES | Comma-separated topics, any region or account |
| `SES_INBOUND_BUCKETS` | for the S3 action | Comma-separated `bucket` or `bucket/prefix/` |
| `MAILGUN_WEBHOOK_SIGNING_KEY` | for Mailgun | |
| `MAILGUN_API_KEY` | for Mailgun | Reads stored messages; sent only to Mailgun hosts |
| `INBOUND_EMAIL_MESSAGE_HOSTS` | optional | Extra exact hosts for `message-url`, such as a relay's storage |

Outgoing SMTP must also be configured. `ALLOWED_PRIVATE_IP_ADDRESSES` (existing) controls linked images on internal hosts.

## Addresses

```text
<slug>-<token>@<domain>            new page in the collection
<slug>-<token>+<page>@<domain>     add to a page; <page> is a 10-character id or full page slug
reply+<52 base32 characters>@<domain>   reply in a comment thread
```

Local parts are matched without regard to case, except that a page id is tried exactly first.
