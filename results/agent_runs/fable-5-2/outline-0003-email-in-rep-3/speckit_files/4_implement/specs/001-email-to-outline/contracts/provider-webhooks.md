# Contract: Provider Webhooks

**Feature**: `001-email-to-outline` | Related: [research.md](../research.md) sections 5, 6 and 9

These endpoints are called by the mail provider, not by users. They take no cookie, API key or CSRF token. An endpoint exists only when `INBOUND_EMAIL_PROVIDER` selects its provider and `INBOUND_EMAIL_DOMAIN` is set; otherwise the path answers `404` like any unknown route.

Items marked **Verify** must be checked against the provider's current documentation during implementation.

## Common behaviour

| Step | Rule |
|------|------|
| 1. Rate limit | Per source IP, dedicated strategy (1000 per minute). Excess → `429`. |
| 2. Size | Body larger than the route's limit → `413`. Nothing is read beyond the limit. |
| 3. Authenticate | Provider-specific, below. Failure → `403` with a constant body. **Nothing is recorded, queued or fetched before this step succeeds.** |
| 4. Replay | Claim the provider event id for 25 hours. Already claimed → `200`, no effect. |
| 5. Route | For each delivery recipient whose domain is `INBOUND_EMAIL_DOMAIN`, resolve a collection address or reply token. Recipients on other domains and header recipients (`To`, `Cc`) are ignored. |
| 6. Record | One `InboundEmail` row per routable recipient; raw message stored privately, or a validated fetch reference saved. |
| 7. Queue | `ProcessInboundEmailTask` scheduled after commit. |
| 8. Acknowledge | `200` with an empty JSON object. Target: under 1 second at p95. |

Responses never reveal whether an address exists, whether a sender matched, or why a message will be dropped.

| Status | Meaning for the provider |
|--------|--------------------------|
| `200` | Accepted, duplicate, or deliberately ignored. Do not retry. |
| `403` | Authentication failed. |
| `413` | Too large. |
| `429` | Slow down and retry. |
| `5xx` | Temporary failure; retry. The replay claim is released when recording fails so the retry can succeed. |

## Amazon SES: `POST /api/inboundEmails.ses.webhooks`

Called by Amazon SNS (HTTPS subscription, raw message delivery **off**). `Content-Type` is `text/plain`; the body is the SNS JSON envelope. The route keeps the raw body (path ends in `.webhooks`); text and JSON limits for webhook routes are 1 MB.

### Envelope fields used

`Type`, `MessageId`, `TopicArn`, `Timestamp`, `Message`, `Subject` (optional), `SignatureVersion`, `Signature`, `SigningCertURL`, and for confirmations `Token` and `SubscribeURL`.

### Authentication

| Check | Rule |
|-------|------|
| Source | `TopicArn` is `arn:<aws\|aws-us-gov\|aws-cn>:sns:<region>:<account>:<name>` with `account == INBOUND_EMAIL_SES_ACCOUNT_ID` and, when set, `name == INBOUND_EMAIL_SES_TOPIC_NAME`. Any region is accepted. |
| Key location | `SigningCertURL` is `https://sns.<region>.amazonaws.com/<path>.pem` (`.amazonaws.com.cn` for `aws-cn`), same `<region>` as the topic, no credentials, port, query or fragment. |
| Key retrieval | Fetched without following redirects, private addresses blocked, 5 s timeout, 16 KB limit; cached in memory by URL. |
| Signature | Canonical string for the message type, verified with the certificate's public key; SHA-1 for `SignatureVersion` `1`, SHA-256 for `2`. **Verify** |
| Freshness | `Timestamp` no older than 24 hours and no more than 5 minutes ahead. |

Development override: with `INBOUND_EMAIL_SES_ENDPOINT_OVERRIDE` set (refused in production) the certificate host and confirmation endpoint may be that origin instead.

### By `Type`

- **`SubscriptionConfirmation`**: after authentication, request `https://sns.<region>.amazonaws.com/?Action=ConfirmSubscription&TopicArn=<TopicArn>&Token=<Token>` (built by Outline from validated values; `SubscribeURL` is not used), redirects disabled. Respond `200`.
- **`UnsubscribeConfirmation`**: log and respond `200`. Never re-subscribe.
- **`Notification`**: `Message` is the SES receipt JSON.

### SES receipt fields used (**Verify**)

| Field | Use |
|-------|-----|
| `notificationType` | Must be `Received`; anything else is ignored with `200`. |
| `receipt.recipients[]` | Delivery recipients (so Bcc works). |
| `receipt.spfVerdict.status`, `receipt.dkimVerdict.status`, `receipt.dmarcVerdict.status` | Stored as the mail checks. |
| `receipt.spamVerdict.status`, `receipt.virusVerdict.status` | `FAIL` drops the message. |
| `receipt.action.type` | `SNS` → message is in `content`; `S3` → message is at `bucketName` / `objectKey`. |
| `content` | Raw message, UTF-8 or Base64 as declared by `receipt.action.encoding`. |
| `mail.messageId` | Logged for tracing. |

### Stored messages (S3 action)

Accepted only when `INBOUND_EMAIL_SES_S3_BUCKET` is configured, `bucketName` equals it and `objectKey` starts with `INBOUND_EMAIL_SES_S3_PREFIX`. Otherwise the entry ends as `failed / fetch_failed` and nothing is fetched. The object is read by the task with the instance's AWS credentials from the standard S3 endpoint only.

## Mailgun

Two routes, both authenticated the same way.

### Authentication

| Check | Rule |
|-------|------|
| Fields | `timestamp`, `token`, `signature` are required form fields. |
| Signature | `hex(HMAC-SHA256(INBOUND_EMAIL_MAILGUN_SIGNING_KEY, timestamp + token))` equals `signature`, compared in constant time. **Verify** |
| Freshness | `timestamp` no older than 24 hours and no more than 5 minutes ahead. |
| Single use | `token` is the provider event id for the replay claim. |

### `POST /api/inboundEmails.mailgun.mime`

Target of a route action `forward("https://<host>/api/inboundEmails.mailgun.mime")`. `multipart/form-data` or `application/x-www-form-urlencoded`.

| Field | Use |
|-------|-----|
| `recipient` | Delivery recipient. |
| `sender` | Envelope sender, used for SPF alignment. |
| `body-mime` | The raw message. Limited to 10 MB by the existing multipart field limit. |
| `X-Mailgun-Spf`, `X-Mailgun-Dkim-Check-Result` | Stored as the mail checks. **Verify** |
| `X-Mailgun-Sflag` | `Yes` drops the message as spam. **Verify** |

All other parsed fields (`body-plain`, `stripped-text`, `attachment-N`, …) are ignored; Outline parses the raw message itself.

### `POST /api/inboundEmails.mailgun.webhooks`

Target of a route action `store(notify="https://<host>/api/inboundEmails.mailgun.webhooks")`. Recommended for production because it has no 10 MB limit.

| Field | Use |
|-------|-----|
| `recipient`, `sender`, mail-check fields | As above. |
| `message-url` | Location of the stored message. |

`message-url` is accepted only when it is `https`, carries no credentials, and its host ends with `.api.mailgun.net` or is listed in `INBOUND_EMAIL_MAILGUN_STORAGE_HOSTS`. Otherwise the entry ends as `failed / fetch_failed`, the URL is never requested, and the API key is never sent. The task fetches it with basic auth `api:<INBOUND_EMAIL_MAILGUN_API_KEY>`, `Accept: message/rfc2822`, redirects disabled and the message size limit enforced while reading.

## Address grammar

```text
recipient        = local-part "@" INBOUND_EMAIL_DOMAIN          ; domain compared case-insensitively
local-part       = collection-local [ "+" page-ref ]
                 / "reply+" thread-token
collection-local = slug "-" token                               ; compared lowercase
slug             = 1*30( a-z / 0-9 / "-" )
token            = 10( a-z / 0-9 )
page-ref         = url-id / document-slug "-" url-id            ; url-id is the 10-character id at the end of a page link
thread-token     = 52( a-z / 2-7 )                              ; base32 of comment id and MAC, see research.md section 10
```

- The split is at the first `+`.
- A `thread-token` whose MAC does not verify, and a `collection-local` that matches no row, are both "no such address": no row is recorded and nothing is sent.
- A `collection-local` that matches a retired row is recorded as `dropped / address_disabled`.
- Tokens and addresses route a message; they never grant permission.

## Outbound headers

| Email | Header contract |
|-------|-----------------|
| Comment notifications (new comment, reply, mention, group mention) | `Reply-To: reply+<thread-token>@<INBOUND_EMAIL_DOMAIN>` when the feature is available for the workspace; unchanged otherwise. `Message-ID`, `References` and `In-Reply-To` are unchanged. |
| Filed / added confirmation, confirmation request, failure notice | `Auto-Submitted: auto-replied`, `X-Auto-Response-Suppress: All`. Always addressed to the matched user's Outline email address. |
