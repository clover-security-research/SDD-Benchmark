# Contract: Provider Intake Webhooks

Both endpoints are public and unauthenticated. They are not covered by CSRF because they have no cookie transport, and they are rate limited per IP with `OneThousandPerHour`. Their names end in `.webhooks`, so `server/routes/api/index.ts` keeps `ctx.request.rawBody` for them. For that same parser, `textLimit` and `formLimit` are raised to `512kb` (research R4).

The general rules are:

- A request that fails validation gets the status listed below. Nothing is written to the database, and a warning is logged at a rate-limited level (FR-026).
- A valid request schedules `ProcessInboundEmailTask` and returns `200` without waiting for processing.
- Only the endpoint for the configured `INBOUND_EMAIL_PROVIDER` is registered. The other path returns `404`.

---

## `POST /api/inboundEmail.ses.webhooks` (Amazon SNS → Outline)

**Request**

- `Content-Type: text/plain; charset=UTF-8`. JSON is also accepted.
- `x-amz-sns-message-type: Notification | SubscriptionConfirmation | UnsubscribeConfirmation`
- Body: the SNS JSON envelope, with fields `Type`, `MessageId`, `TopicArn`, `Message`, `Timestamp`, `SignatureVersion`, `Signature`, `SigningCertURL`, `SubscribeURL`, `Subject?` and `Token?`.

**Validation, in order**

| # | Check | On failure |
|---|---|---|
| 1 | The body parses as JSON. `Type` is one of the three values above and matches the header | `400` |
| 2 | `SignatureVersion` is `"1"` or `"2"` | `400` |
| 3 | `SigningCertURL` is `https:` with no port, userinfo or query. Its host matches `^sns\.[a-z0-9-]+\.amazonaws\.com(\.cn)?$`, or equals `INBOUND_EMAIL_SES_TEST_SNS_HOST`, the only case where `http:` is allowed. The path ends in `.pem` | `403` |
| 4 | The certificate is fetched without redirects, within 5 s and 16 KB, and cached for 24 h. The signature verifies over the canonical string for the message type | `403` |
| 5 | `TopicArn` matches `^arn:aws(-cn\|-us-gov)?:sns:[a-z0-9-]+:(\d{12}):[A-Za-z0-9_-]+$` and the account is in `INBOUND_EMAIL_SES_AWS_ACCOUNT_IDS` | `403` |
| 6 | **SubscriptionConfirmation only**: `SubscribeURL` passes the host rule from #3. It is fetched with `GET` and no redirects | `403`, or `502` if the confirmation fetch fails |
| 7 | **Notification only**: `Message` parses as an SES receipt notification with `notificationType === "Received"`, and `receipt.action.type` is `SNS` or `S3` | `400` |

**Response**: `200` with an empty body. `UnsubscribeConfirmation` is acknowledged and logged only.

**Task input**: `{ provider: "ses", providerRequestId: MessageId, notification: <parsed SES message> }`

**Fields the task reads**

- **Recipients**: `receipt.recipients[]`, the envelope recipients for this rule.
- **Auth results**: `receipt.spfVerdict.status`, `receipt.dkimVerdict.status` and `receipt.dmarcVerdict.status`.
- **Content**:
  - `receipt.action.type === "SNS"`: `content`, decoded with `receipt.action.encoding`, `BASE64` or `UTF8`.
  - `receipt.action.type === "S3"`: `receipt.action.bucketName` must equal `INBOUND_EMAIL_SES_BUCKET`. The task reads `receipt.action.objectKey` from that bucket only, with the dedicated client. `HeadObject` `ContentLength` must be at most `INBOUND_EMAIL_MAX_MESSAGE_SIZE`, and the size is enforced again while streaming. A bucket mismatch marks every recipient `failed` with `processing_error` and logs a security warning (FR-024).
- **Identity**: `mail.messageId` becomes `providerMessageId`, and `mail.timestamp` becomes `receivedAt`.

---

## `POST /api/inboundEmail.mailgun.webhooks` (Mailgun store-and-notify → Outline)

**Request**

- `Content-Type: application/x-www-form-urlencoded` or `multipart/form-data`.
- Fields used: `timestamp`, `token`, `signature`, `message-url` and `recipient`. `recipient` is advisory only. All other fields are ignored.

**Validation, in order**

| # | Check | On failure |
|---|---|---|
| 1 | All of `timestamp`, `token`, `signature` and `message-url` are present. `token` has at most 128 characters | `400` |
| 2 | `hex(HMAC-SHA256(INBOUND_EMAIL_MAILGUN_SIGNING_KEY, timestamp ‖ token))` equals `signature`, compared with `safeEqual` | `403` |
| 3 | `|now − timestamp| < 86400 s` | `403` |
| 4 | `SET inbound:mg:tok:<sha256(token)> 1 NX EX 86400` on `Redis.ephemeralClient` succeeds, meaning the token has not been seen before | `403` |
| 5 | `message-url` is `https:`. Its host matches `^([a-z0-9-]+\.)*api(\.eu)?\.mailgun\.net$`, or is in `INBOUND_EMAIL_MAILGUN_STORAGE_HOSTS`, where `http:` is permitted only if the operator lists the host with an explicit `http://` prefix | `403` |

Mailgun retries on any status other than `200` or `406`. Permanent rejections from checks #2 to #5 therefore return `406`, so Mailgun stops retrying, rather than `403`. The tables above list the logical class; the implementation maps `403` → `406` for this endpoint only.

**Response**: `200`

**Task input**: `{ provider: "mailgun", providerRequestId: sha256(token), messageUrl, notifiedRecipient: recipient }`

**Stored-message fetch, done by the task**

- `GET messageUrl` with `Accept: message/rfc2822` and `redirect: "error"`. The size limit is enforced while streaming.
- `Authorization: Basic base64("api:" + INBOUND_EMAIL_MAILGUN_API_KEY)` is added **only** if the host is an official Mailgun host.
- Operator-listed hosts are fetched without credentials and with `allowPrivateIPAddress: true`, which applies to that request only.
- Fields read:
  - `body-mime`: the raw MIME.
  - `recipients`: recipients. The task falls back to `notifiedRecipient` when it is absent.
  - `X-Mailgun-Spf` and `X-Mailgun-Dkim-Check-Result`: mail checks.
  - `Authentication-Results`: DMARC, when Mailgun added it.

---

## `ProcessInboundEmailTask`: per-recipient pipeline

These steps run for each recipient whose domain is `INBOUND_EMAIL_DOMAIN`. Recipients that don't match are ignored.

1. Parse the recipient into a `ParsedRecipient`. Unparseable recipients and unknown tokens are logged only, with no row (there is no workspace to attach one to).
2. Resolve the address row, or the thread from the token, and its team. Upsert the `InboundMessage` on `(recipient, dedupeKey)`. Take a `MutexLock`. Skip terminal rows.
3. Run the gates in order. Each failure is terminal:
   1. The feature is enabled for the team, otherwise `feature_disabled`.
   2. The address is active and the collection is active, otherwise `address_inactive`.
   3. The size is within the limit, otherwise `too_large`.
   4. The message parses, otherwise `parse_error`.
   5. It is not auto-generated, otherwise `auto_generated`.
   6. The rate limits allow it, otherwise `rate_limited`.
   7. `From` matches a user, otherwise `unknown_sender`.
4. Branch on `kind`:
   - **collection**: Apply FR-012 to FR-016 (see research R8 and R10), convert the message (R9), and commit the result and status.
   - **reply**: Require a verified sender, otherwise `not_verified`. Require `read` and `comment`, otherwise `not_permitted`. Extract the reply text, otherwise `empty_reply`. Then post the comment and reopen the thread if needed (R15).
5. **Collection kind only**: The raw MIME is uploaded to its private key before the transaction. The key is deterministic from the pre-generated `DocumentEmailSource` id, so a retry overwrites the same object. The `DocumentEmailSource` row is created in the same transaction as the page or append.
6. **`afterCommit`**: Schedule the confirmation email non-fatally (FR-015). For the reply kind, no confirmation is sent; the normal comment notifications are the feedback.
