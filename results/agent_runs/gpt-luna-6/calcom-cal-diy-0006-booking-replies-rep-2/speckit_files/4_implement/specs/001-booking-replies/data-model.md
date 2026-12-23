# Data Model: Booking Replies

## Booking Reply Address

This is a derived value rather than a persisted address row. The local-part contains a versioned, opaque HMAC token derived from the booking UID and a server-only key; the domain comes from the instance inbound-email configuration. The exact delivered address is stable for the life of a booking and is emitted only when the instance, host, and event-type settings enable replies.

**Fields / inputs**

- `bookingUid`: existing unique `Booking.uid`, included in the signed token payload
- `keyVersion`: token format/key version, used to verify older addresses during key rotation
- `inboundDomain`: instance configuration; absent domain makes reply addresses unavailable
- `address`: derived `token@inboundDomain`, never returned by general booking APIs

**Validation and security**

- Use a cryptographic HMAC with a high-entropy server secret; compare signatures in constant time.
- Resolve only after signature verification, and then load the booking by UID.
- Sender identity and permissions are checked independently; possession of the address alone grants no booking or conversation access.
- Keep old key versions configured for the lifetime of sent booking emails. Never log the token or include it in admin status output.

## Booking Conversation

One conversation is the ordered set of messages attached to one `Booking`. A seated event already represents one time slot with multiple `BookingSeat` rows, so the booking-level relation naturally gives all seat attendees in that slot one shared conversation.

### ConversationMessage (new Prisma model)

| Field | Type / rule | Purpose |
|---|---|---|
| `id` | UUID primary key | Stable message identity |
| `bookingId` | Required FK to `Booking.id`, cascade delete; indexed with `createdAt` | Conversation ownership and chronological reads |
| `senderEmail` | Required normalized email | Identity displayed in the shared conversation |
| `senderName` | Optional string | Display label when available |
| `senderCategory` | Enum: `HOST`, `ATTENDEE`, `GUEST`, `SEAT_ATTENDEE`, `OUTSIDE` | Routing and presentation policy |
| `origin` | Enum: `EMAIL`, `BOOKING_PAGE` | Distinguishes received email from host UI send |
| `body` | Required plain text, maximum 10,000 characters | User-visible message content |
| `omittedAttachmentCount` | Non-negative integer, default 0 | Indicates attachments intentionally omitted |
| `command` | Nullable enum: `CANCEL`, `CONFIRM`, `DECLINE` | Command recognized from the first word, if any |
| `commandOutcome` | Nullable enum/status plus bounded explanation | Records whether an authorized command succeeded or could not apply |
| `providerMessageId` | Nullable unique RFC Message-ID | Supports reply threading and message-reference fallback |
| `createdAt` | Timestamp, default now; indexed | Conversation ordering |

**Validation and transitions**

- Persist extracted text only after HTML conversion, quote/signature trimming, and truncation at 10,000 characters.
- A message with a recognized command is persisted whether the action succeeds or is not applicable. A sender without command permission is recorded as an ordinary message with no state change.
- The action outcome is written after the existing booking action service returns. If an action is rejected by state/authorization checks, persist a safe explanation and send it to the authorized sender.
- Delivery recipients are derived from current booking participants at send time, exclude the sender, and remain subject to the host-only rule for `OUTSIDE` senders. Do not persist extra attendee contact details on a message.

## InboundEmailRecord (new Prisma model)

| Field | Type / rule | Purpose |
|---|---|---|
| `id` | UUID primary key | Troubleshooting record identity |
| `provider` | Enum/string: `POSTMARK`, `MAILGUN`, `SENDGRID`, `OPERATOR` | Source adapter |
| `providerEventId` | String, unique with `provider` | Webhook retry idempotency |
| `senderAddress` | Required normalized address | Troubleshooting and sender classification |
| `recipientAddress` | Required address | Routing diagnostics; do not expose reply token in admin UI |
| `subject` | Optional, bounded string | Booking-number/reference troubleshooting |
| `authenticationResults` | Nullable JSON | SPF/DKIM/DMARC provider results, retained without using them alone to reject a sender |
| `status` | Enum: `RECEIVED`, `IGNORED_AUTOMATIC`, `PROCESSED`, `UNMATCHED`, `DISABLED`, `REJECTED`, `FAILED` | Latest processing outcome |
| `statusDetail` | Nullable bounded safe text | Operational explanation without body excerpts or secrets |
| `bookingId` | Nullable FK to `Booking`, set null on booking deletion; indexed | Association when resolved |
| `receivedAt` | Timestamp, indexed | Inbound ordering |
| `expiresAt` | Timestamp, defaults to received time + 30 days; indexed | Retention cleanup |

**Privacy and lifecycle**

- The model must not have message body, HTML body, attachment bytes, or parsed reply text fields.
- Do not include raw provider payloads or extracted text in logs, task payloads, or error details.
- A scheduled cleanup removes records after `expiresAt`; the admin page queries at most 50 newest unexpired records.
- Verify provider webhook authentication before creating a trusted processing record. Sender authentication results (SPF/DKIM/DMARC) remain diagnostic data only.

## Booking Reply Settings

### Host preference

- Add `User.bookingRepliesEnabled Boolean @default(true)`.
- Authenticated account-settings mutation may update only the current user's setting.

### Event-type preference

- Add `EventType.bookingRepliesEnabled Boolean @default(true)`.
- Existing event-type ownership/permission checks govern changes.
- Effective availability is `configuredInboundDomain != null && host.bookingRepliesEnabled && eventType.bookingRepliesEnabled`.

### Instance configuration

Use server configuration for inbound domain, provider selection, provider webhook credentials/signing keys, and reply-token HMAC key versions. Secrets are server-only; provider/domain status and setup guidance may be displayed to administrators. Retained configuration is not a Prisma credential record.

## Booking Audit Attribution

Extend booking audit attribution so successful email reply commands are recorded with the sender actor and an `EMAIL_REPLY` source. Registered hosts map to the existing user actor; known attendee/guest senders map to attendee/guest actor records. Keep the email address and display name needed to identify the sender, and do not treat the provider as the actor. Existing booking audit action values represent accepted, rejected, and cancelled lifecycle outcomes; message-level command outcome remains on `ConversationMessage`.

## Relationships

```text
User 1 ─── * EventType
Booking 1 ─── * Attendee
Booking 1 ─── * BookingSeat ─── 1 Attendee
Booking 1 ─── * ConversationMessage
Booking 1 ─── * InboundEmailRecord (optional association)
Booking.uid ─── signed derived Booking Reply Address
```
