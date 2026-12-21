# Contract: Inbound Provider Endpoints

Two endpoints receive notifications from the mail provider. Only the endpoint of the configured provider exists; the other, and both when the feature is off, answer `404` with no body processing (FR-035, FR-047).

Common rules:

- No session, API key or CSRF token is used. Authenticity comes only from the checks below.
- Checks run in the listed order. The first failure ends the request. **Before step "accept", nothing is written to the database, file storage or the queue, and no outbound request is made except where a step says so.**
- Failure responses carry a fixed short body and never echo input.
- After "accept" the endpoint answers `200` immediately; all further work happens in `ProcessInboundEmailTask`.
- Items marked *verify* depend on provider documentation (see research R3 – R5).

## `POST /api/inboundEmail.ses.webhooks`

Body: an Amazon SNS message as JSON, sent with `Content-Type: text/plain`. Parsed from the raw body; maximum 300 KB.

| # | Check | On failure |
|---|---|---|
| 1 | Body is JSON with `Type` in `Notification`, `SubscriptionConfirmation`, `UnsubscribeConfirmation` and the fields that type requires. | 400 |
| 2 | `SigningCertURL` is `https`, default port, host matches `^sns\.[a-z0-9-]+\.amazonaws\.com(\.cn)?$`, path ends `.pem`, no user-info. | 403, no request made |
| 3 | `TopicArn` parses, and its account id is in `INBOUND_EMAIL_SES_ACCOUNT_IDS` or the ARN is in `INBOUND_EMAIL_SES_TOPIC_ARNS`. | 403, no request made |
| 4 | Certificate fetched from the URL validated in step 2 (redirects disabled, size-capped, cached); `Signature` verifies over the SNS canonical string for the message type with the algorithm for `SignatureVersion`. | 401 |
| 5 | `Timestamp` is no older than 8 hours 5 minutes and no more than 5 minutes in the future. | 401 |
| 6 | Replay key for `MessageId` claimed (`SET NX`, TTL = window). | 200, no effect |
| 7 | **Accept.** | |

After acceptance, by type:

- **`SubscriptionConfirmation`**: `SubscribeURL` must be `https` on `sns.<region>.amazonaws.com`, with `<region>` equal to the region in `TopicArn`. If so it is requested once, redirects disabled. If not, it is not requested and a warning is logged.
- **`UnsubscribeConfirmation`**: logged; nothing else.
- **`Notification`**: `Message` is parsed as an SES receipt notification (`notificationType = Received`).
  - Inline `content`: staged to private storage and a job is queued.
  - `receipt.action.type = S3`: a job is queued with the bucket and key. The task reads the object only if the bucket equals `INBOUND_EMAIL_SES_S3_BUCKET` and the key starts with `INBOUND_EMAIL_SES_S3_PREFIX`; otherwise the message is recorded as Failed (`source_not_allowed`) and nothing is fetched.
  - Recipients are `receipt.recipients`; mail-check verdicts are the `receipt.*Verdict.status` values.

## `POST /api/inboundEmail.mailgun.webhooks`

Body: form fields from a Mailgun route with a `store(notify=…)` action. Maximum size `INBOUND_EMAIL_MAX_SIZE` (*verify* actual payload).

| # | Check | On failure |
|---|---|---|
| 1 | `timestamp`, `token`, `signature` and `message-url` are present and are single string values. | 400 |
| 2 | `signature` equals `HMAC-SHA256(INBOUND_EMAIL_MAILGUN_SIGNING_KEY, timestamp + token)`, constant-time comparison. | 401 |
| 3 | `timestamp` is no older than 8 hours 5 minutes and no more than 5 minutes in the future. | 401 |
| 4 | `message-url` is `https`, default port, no user-info, and its host is a Mailgun storage host or listed in `INBOUND_EMAIL_MAILGUN_STORAGE_HOSTS`. | 403, no request made |
| 5 | Replay key for `token` claimed (`SET NX`, TTL = window). | 200, no effect |
| 6 | **Accept**: a job is queued with `message-url` only. | |

Every other posted field is ignored because the signature does not cover it. The task retrieves the message from `message-url` with the API key, redirects disabled and a bounded read, and takes recipient, sender, headers and body from the retrieved message.

## What the task guarantees after acceptance

| Property | Guarantee |
|---|---|
| Destination | Each delivered-to address at `INBOUND_EMAIL_DOMAIN` is handled separately; other recipients are ignored. |
| Idempotency | One row per `(provider, providerMessageId, recipient)`; at most one page, section or comment per row. |
| Retries | 1 + 3 attempts with increasing delay; then Failed. |
| Outbound requests | Only: the provider retrieval above, and linked images through the instance's filtered fetch (private addresses only if listed in `ALLOWED_PRIVATE_IP_ADDRESSES`). |
| Email sent | Only to the matched user's Outline address; never to an address taken only from the message; never for automated mail; never to unknown or not-permitted senders. |

## Address grammar

```text
collection address : <slug>-<token>@<INBOUND_EMAIL_DOMAIN>
                     slug  = [a-z0-9-]{1,40}
                     token = [a-z0-9]{10}
append             : <slug>-<token>+<page>@<INBOUND_EMAIL_DOMAIN>
                     page  = a page URL id, or a full page slug ending in the URL id
reply              : reply+<thread-token>@<INBOUND_EMAIL_DOMAIN>
                     thread-token = [a-z2-7]{52}
```

The part before `+` and the domain are matched case-insensitively. The page id is matched exactly. `reply` is reserved and can never be a collection local part because collection local parts always end in `-<token>`.
