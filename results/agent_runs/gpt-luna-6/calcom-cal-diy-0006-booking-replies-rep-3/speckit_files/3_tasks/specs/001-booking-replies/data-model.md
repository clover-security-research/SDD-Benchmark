# Data Model: Booking Replies

The schema below describes the proposed logical model. Physical Prisma names and relation names should follow the repository's existing schema conventions during implementation. All database reads should use explicit `select` projections.

## BookingReplyConversation

One conversation belongs to one canonical `Booking`. All attendees and seat attendees associated with that booking share the same conversation.

| Field | Type | Rules |
|---|---|---|
| `id` | cuid/UUID string | Primary key |
| `bookingId` | integer | Required, unique foreign key to `Booking.id`; cascade with booking deletion |
| `replyTokenHash` | string | Required, unique hash of a cryptographically random token; raw token is never stored |
| `createdAt` | datetime | Required, defaults to creation time |
| `disabledAt` | datetime nullable | Non-null when future messages must receive the unavailable notice |
| `lastMessageAt` | datetime nullable | Updated when a conversation message is accepted |

**Validation and transitions**:

- Create lazily when the first eligible booking email is sent. All eligible emails for the booking use the same raw token-derived Reply-To address.
- Token uniqueness is enforced by the hash index. Address resolution hashes the supplied token and queries by the hash.
- New messages require an enabled instance domain and effective host/event-type setting. When disabled, preserve the tombstone mapping so old addresses return the generic unavailable notice.
- A booking deletion cascades the conversation and messages, following the booking's existing child-data lifecycle.

## BookingReplyMessage

An immutable plain-text conversation entry, including messages received by email and messages sent by the host from booking details.

| Field | Type | Rules |
|---|---|---|
| `id` | cuid/UUID string | Primary key |
| `conversationId` | string | Required foreign key to `BookingReplyConversation.id`, indexed with `createdAt` |
| `senderEmail` | string | Required, normalized email address captured from verified From/envelope data |
| `senderName` | string nullable | Sanitized display name when available |
| `senderRole` | enum | `HOST`, `ATTENDEE`, `GUEST`, `SEAT_ATTENDEE`, or `OUTSIDE` |
| `source` | enum | `EMAIL` or `HOST_WEB` |
| `body` | text | Required extracted plain text, 1–10,000 characters; no HTML or quoted history |
| `omittedAttachmentCount` | integer | Non-negative; attachment bytes are never persisted |
| `relayStatus` | enum | `NOT_APPLICABLE`, `SENT`, `SUPPRESSED_DAILY_LIMIT`, or `FAILED` |
| `command` | enum nullable | `CANCEL`, `CONFIRM`, or `DECLINE` for a successful recognized command |
| `commandOutcome` | string nullable | Safe result summary for booking history; excludes full message body unless it is the explicit reason |
| `createdAt` | datetime | Required, defaults to creation time |
| `inboundReceiptHash` | string nullable | Unique hashed provider/message identity for inbound delivery deduplication |

**Validation and transitions**:

- Exact command recognition is performed on the first extracted word, case-insensitively. Unauthorized recognized commands become ordinary messages; they do not populate successful command fields.
- Reject an extracted body over 10,000 characters in full. Never truncate and partially deliver it.
- Persist valid ordinary messages even after the daily relay quota is exhausted; mark those messages `SUPPRESSED_DAILY_LIMIT`.
- Successful lifecycle commands create an append-only `BookingAudit` entry with source `EMAIL`, the existing `CANCELLED`, `ACCEPTED`, or `REJECTED` action, and the new `EMAIL` actor type with the exact sender address. Extend actor rendering so host booking history displays that address. Ensure this write occurs even when optional organization audit views are disabled. Store the command outcome on the associated message for conversation rendering. A command with incompatible booking state returns an explanatory notice and does not change booking state.
- For outside senders, display and email identity according to the existing booking visibility rules; full email identity is available to the host for identifying the outside sender.

## BookingReplyDailyRelayCounter

Atomically reserves the per-conversation daily outbound message quota.

| Field | Type | Rules |
|---|---|---|
| `conversationId` | string | Required foreign key to `BookingReplyConversation.id` |
| `utcDate` | date | Required UTC calendar day |
| `reservedCount` | integer | Required, between 0 and 50 |

**Key**: Unique composite key `(conversationId, utcDate)`. Increment with a conditional atomic update/transaction only when the stored count is below 50. Reserve one unit before creating relay delivery rows. When the limit is reached, save the conversation message without email delivery.

## BookingReplyDelivery

An outbound delivery intent for a relay, command result notice, or unavailable/size notice. The dispatcher loads content from the associated message or generates the fixed notice; it does not copy message bodies into this table.

| Field | Type | Rules |
|---|---|---|
| `id` | cuid/UUID string | Primary key |
| `idempotencyKey` | string | Required, unique key derived from inbound receipt/message and recipient |
| `conversationMessageId` | string nullable | Foreign key to the source message where applicable |
| `recipientAddress` | string | Required target address |
| `deliveryType` | enum | `MESSAGE_RELAY`, `COMMAND_NOTICE`, or `UNAVAILABLE_NOTICE` |
| `status` | enum | `PENDING`, `SENT`, or `FAILED` |
| `attemptCount` | integer | Non-negative |
| `lastFailureCode` | string nullable | Sanitized operational code only |
| `createdAt` | datetime | Required, defaults to creation time |
| `sentAt` | datetime nullable | Set on successful transport handoff |

**Validation and retention**: Add each recipient once per source operation. Dispatch pending rows from the feature tasker/queue path; retries reuse the same row and key. Delete delivery diagnostics older than 30 days. Never store the body or attachment data in the row.

## BookingReplyEmailReference

Maps outbound booking-email and relayed-message RFC822 identifiers to a conversation for the final routing fallback.

| Field | Type | Rules |
|---|---|---|
| `id` | cuid/UUID string | Primary key |
| `conversationId` | string | Required foreign key to `BookingReplyConversation.id`, indexed |
| `messageId` | string | Required normalized RFC822 Message-ID, globally unique |
| `createdAt` | datetime | Required, defaults to creation time |

**Validation**: Store an entry only when an outbound Message-ID is available. For incoming messages, try `In-Reply-To` then each `References` value and accept only an exact match to a stored ID.

## BookingReplyInboundReceipt

A minimal idempotency ledger that survives deletion of operational diagnostics.

| Field | Type | Rules |
|---|---|---|
| `id` | cuid/UUID string | Primary key |
| `receiptHash` | string | Required, unique HMAC/hash of provider identity plus provider message ID |
| `receivedAt` | datetime | Required, defaults to receipt time |
| `outcome` | enum | `PROCESSING`, `PROCESSED`, `IGNORED`, or `FAILED` |

**Validation**: Claim a receipt atomically before commands or outbound effects. A duplicate returns the saved outcome and performs no additional message creation, booking action, or relay. Do not store raw provider IDs, sender/body content, or attachment data here.

## BookingReplyInboundLog

Short-lived diagnostics for the instance-admin delivery status view.

| Field | Type | Rules |
|---|---|---|
| `id` | cuid/UUID string | Primary key |
| `receiptHash` | string | Required unique link to the idempotency ledger |
| `senderAddress` | string nullable | Required when supplied by the authenticated inbound transport |
| `recipientAddress` | string nullable | Inbound envelope recipient |
| `subject` | string nullable | Parsed subject; no body content |
| `authenticationResults` | JSON nullable | Sanitized SPF/DKIM/DMARC or provider verification results |
| `status` | enum | `RECEIVED`, `IGNORED_AUTOMATED`, `ROUTED`, `MESSAGE_SAVED`, `COMMAND_APPLIED`, `UNAVAILABLE`, `REJECTED`, or `FAILED` |
| `bookingUid` | string nullable | Opaque booking UID when resolved; no numeric database ID in admin display |
| `failureCode` | string nullable | Stable safe diagnostic code |
| `failureDetail` | string nullable | Sanitized operational explanation; never body or raw headers |
| `createdAt` | datetime | Required, indexed for newest-first list and 30-day cleanup |

**Retention**: Delete records older than 30 days. Do not include MIME body, extracted reply text, attachment name/content, or full raw headers. Only administrators can inspect these diagnostics; the view shows the latest 50.

## Booking Replies Settings

### Instance deployment configuration

Read server-only settings from environment configuration, validated together:

- `BOOKING_REPLIES_INBOUND_DOMAIN`: reply-address domain; required to enable the feature.
- `BOOKING_REPLIES_INBOUND_METHOD`: selected hosted ingress or `self_hosted` setup label for operator guidance.
- `BOOKING_REPLIES_INBOUND_WEBHOOK_SECRET`: required secret for signed inbound requests; never returned to UI or status APIs.

If any required value is missing or invalid, effective Booking Replies availability is false. Do not reuse or mutate `EMAIL_SERVER`, `EMAIL_FROM`, or other outbound configuration.

### Host setting

Add `User.bookingRepliesEnabled Boolean @default(false)`. It is the host's global opt-in and can be enabled only while instance inbound configuration is available.

### Event-type setting

Add `EventType.bookingRepliesEnabled Boolean? @default(null)`. `null` inherits the host setting; `true` opts the event type in only when the host setting is true; `false` disables only that event type. Effective enablement is the conjunction of valid instance configuration, host setting, and event-type resolution.

## Relationships

```text
Booking 1 ────── 0..1 BookingReplyConversation
BookingReplyConversation 1 ────── * BookingReplyMessage
BookingReplyConversation 1 ────── * BookingReplyEmailReference
BookingReplyConversation 1 ────── * BookingReplyDailyRelayCounter
BookingReplyMessage 1 ────── * BookingReplyDelivery
BookingReplyInboundReceipt 1 ────── 0..1 BookingReplyInboundLog
BookingReplyInboundReceipt 1 ────── 0..1 BookingReplyMessage (via unique receipt hash)
Booking 1 ────── * BookingAudit (existing append-only history; email commands use `EMAIL` source and actor)
User 1 ────── * EventType
```

## Lookup and concurrency indexes

- Unique: `BookingReplyConversation.bookingId`, `replyTokenHash`
- Unique: `BookingReplyEmailReference.messageId`
- Unique: `BookingReplyInboundReceipt.receiptHash`
- Unique nullable: `BookingReplyMessage.inboundReceiptHash`
- Unique: `BookingReplyDailyRelayCounter(conversationId, utcDate)`
- Unique: `BookingReplyDelivery.idempotencyKey`
- Composite: `BookingReplyMessage(conversationId, createdAt)`
- Composite: `BookingReplyDelivery(status, createdAt)` for pending dispatch
- Composite: `BookingReplyInboundLog(createdAt desc)` and `BookingReplyInboundLog(status, createdAt desc)`

