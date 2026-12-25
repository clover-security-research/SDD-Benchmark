# Data Model: Booking Replies

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

This describes the entities, fields, relationships, validation and state changes. It is not the Prisma schema; the exact schema is written in PR 1. Field types are given in Prisma terms because that is the repository's ORM. Repository rules apply: only repositories touch these models, and reads use `select`.

## Changes to existing models

### `Booking` (packages/prisma/schema.prisma, around line 851)

| Field | Type | Notes |
|---|---|---|
| `conversationId` | `Int?` | FK to `BookingConversation`. Set when the booking's first booking email is sent (spec: no backfill). Nullable so existing rows stay valid. Index on `conversationId`. |

Relation: `conversation BookingConversation? @relation(fields: [conversationId], references: [id], onDelete: SetNull)`. `SetNull` is used so that deleting one seat does not remove the shared conversation; the conversation is deleted by the service when its last booking is removed (research D-3).

### `EventType` (packages/prisma/schema.prisma, around line 156)

| Field | Type | Notes |
|---|---|---|
| `allowBookingReplies` | `Boolean?` | `null` = follow the host setting; `false` = off; `true` = on (when the host also allows). Default `null`. |

### `User` (packages/prisma/schema.prisma, around line 401)

| Field | Type | Notes |
|---|---|---|
| `allowBookingReplies` | `Boolean` | Default `true` (FR-029). |

## New models

### `BookingConversation`

One reply address and the thread behind it. One per non-seated booking; one per seated time slot (research D-3).

| Field | Type | Constraints / notes |
|---|---|---|
| `id` | `Int` | PK, autoincrement |
| `token` | `String` | Unique. 20 characters, lowercase alphanumeric, generated from `crypto.randomBytes` (research D-2). Forms the reply address local part after `reply+`. |
| `createdAt` | `DateTime` | Default `now()` |
| `bookings` | `Booking[]` | Relation (back-reference from `Booking.conversationId`) |
| `messages` | `BookingConversationMessage[]` | Relation, cascade delete |

Validation: `token` must match `^[a-z0-9]{20}$`. Generated, never user-supplied.

### `BookingConversationMessage`

One saved reply or host-sent message on a conversation.

| Field | Type | Constraints / notes |
|---|---|---|
| `id` | `Int` | PK, autoincrement |
| `conversationId` | `Int` | FK, cascade delete, indexed with `createdAt` |
| `bookingId` | `Int?` | The booking the command targeted (for seated slots, the seat's booking). FK `SetNull`. |
| `attendeeId` | `Int?` | Attendee record when the sender is one (FR-008). FK `SetNull`. |
| `senderKind` | `enum BookingReplySenderKind` | `HOST`, `ATTENDEE`, `GUEST`, `SEAT_ATTENDEE`, `OUTSIDE` |
| `senderEmail` | `String` | Normalised From address (lowercase, trimmed). |
| `senderName` | `String?` | Display name from From header or the attendee record. |
| `body` | `String` | New text only, at most 10,000 characters (FR-019), HTML already converted to text (FR-005). |
| `truncated` | `Boolean` | Default `false`. True when body was cut at 10,000 characters. |
| `attachmentsDropped` | `Int` | Default `0` (FR-018). |
| `command` | `enum BookingReplyCommand?` | `CANCEL`, `CONFIRM`, `DECLINE`, or null for a plain message (FR-006). |
| `commandReason` | `String?` | Rest of the first line for CANCEL / DECLINE (FR-006). |
| `commandResult` | `enum BookingReplyCommandResult?` | `APPLIED`, `REFUSED_NOT_PERMITTED`, `FAILED`, `NOT_APPLICABLE` (FR-023). |
| `commandFailureReason` | `String?` | Short, machine-stable code, e.g. `BOOKING_ALREADY_ENDED`, `NOT_AWAITING_CONFIRMATION`, `CANCELLATION_NOT_ALLOWED`. The human text comes from translations. |
| `relayed` | `Boolean` | Default `false`. True when relayed by email (FR-013). False for unmatched-cap, empty, or outside-only cases as applicable. |
| `relayPausedByCap` | `Boolean` | Default `false`. True when saved but not relayed because of the 50/day cap (FR-026). |
| `inboundEmailId` | `Int?` | FK to `InboundEmailRecord`, `SetNull`. Links the message to its inbound log entry. |
| `createdAt` | `DateTime` | Default `now()` |

Indexes: `(conversationId, createdAt)`; `(conversationId, relayed, createdAt)` for the daily cap count; `inboundEmailId`.

Validation rules:
- `body.length <= 10000` after truncation; `truncated` is true iff original length was greater.
- `command` is set only when `senderKind` is permitted by the matrix in `contracts/command-grammar.md`; a refused command has `command` set and `commandResult = REFUSED_NOT_PERMITTED` (FR-010 says a command from a non-permitted sender is handled as a message, so for refused commands `command` is set to null and the body is treated as a message; see state rules below).
- `commandReason` is at most 500 characters.

### `InboundEmailRecord`

Log entry for one inbound email, kept 30 days (FR-034). Created for every authenticated inbound request, including ignored and failed ones. Not created for requests rejected by authentication (research D-6).

| Field | Type | Constraints / notes |
|---|---|---|
| `id` | `Int` | PK, autoincrement |
| `providerMessageId` | `String` | Unique. Provider's message id, or the `Message-ID` header when the provider gives only that. Dedupe key (FR-027). |
| `provider` | `enum BookingReplyProvider` | `POSTMARK`, `MAILGUN`, `SENDGRID`, `OWN_SERVER` |
| `receivedAt` | `DateTime` | Time the request was accepted |
| `fromAddress` | `String` | Normalised From address |
| `toAddresses` | `String[]` | Recipients as received (the reply address appears here) |
| `subject` | `String` | Subject as received (truncated to 998 characters for storage) |
| `authResults` | `Json?` | SPF / DKIM / DMARC results as reported by the provider. Stored for troubleshooting only; never used to reject (FR-008). |
| `status` | `enum InboundEmailStatus` | `QUEUED`, `PROCESSED`, `IGNORED`, `FAILED` (FR-034) |
| `ignoredReason` | `String?` | e.g. `AUTO_SUBMITTED`, `BOUNCE`, `NO_NEW_TEXT`, `UNKNOWN_ADDRESS`, `BOOKING_REPLIES_OFF` |
| `pendingPayload` | `Json?` | Transient. The normalised message between accept and process, so the body never enters the queue payload or logs (research D-17). Cleared when the record reaches a terminal status. |
| `bookingId` | `Int?` | Booking matched, if any. FK `SetNull`. |
| `conversationId` | `Int?` | Conversation matched, if any. FK `SetNull`. |
| `matchedBy` | `enum BookingReplyMatchMethod?` | `REPLY_TOKEN`, `BOOKING_NUMBER_IN_SUBJECT`, `THREAD_REFERENCE` (FR-004). Null when unmatched. |
| `mismatchNote` | `String?` | Set when the booking number and token disagree; the token wins (edge case). |
| `error` | `String?` | Error code only, never the body (FR-035). |
| `attempts` | `Int` | Default `0`. Incremented by the task; max 3 (FR-036). |
| `createdAt` | `DateTime` | Default `now()` |
| `updatedAt` | `DateTime?` | `@updatedAt` |

Indexes: `providerMessageId` (unique); `(createdAt)` for the 30-day cleanup and the admin "last 50" query; `(provider, createdAt)`.

### `BookingEmailMessageId`

Stores the `Message-ID` of each booking email Cal.diy sends, so an inbound reply that carries `In-Reply-To` or `References` can be matched to its booking (FR-004, research D-8).

- `messageId String @unique`: the value nodemailer returns as `info.messageId`. Unique, so a repeated save is a no-op.
- `bookingId Int`: foreign key to `Booking`, `onDelete: Cascade`. Indexed.
- Written only when the booking has a conversation (feature on). Errors are logged and never fail the send (`packages/emails/lib/bookingReplyEmailTracking.ts`).

## Enums (new)

- `BookingReplySenderKind`: `HOST`, `ATTENDEE`, `GUEST`, `SEAT_ATTENDEE`, `OUTSIDE`
- `BookingReplyCommand`: `CANCEL`, `CONFIRM`, `DECLINE`
- `BookingReplyCommandResult`: `APPLIED`, `REFUSED_NOT_PERMITTED`, `FAILED`, `NOT_APPLICABLE`
- `BookingReplyProvider`: `POSTMARK`, `MAILGUN`, `SENDGRID`, `OWN_SERVER`
- `InboundEmailStatus`: `QUEUED`, `PROCESSED`, `IGNORED`, `FAILED`
- `BookingReplyMatchMethod`: `REPLY_TOKEN`, `BOOKING_NUMBER_IN_SUBJECT`, `THREAD_REFERENCE`

Enum values are uppercase, matching existing Prisma enums in the schema.

## Relationships

```text
BookingConversation 1 ── * Booking                    (Booking.conversationId, SetNull)
BookingConversation 1 ── * BookingConversationMessage (cascade)
Booking             1 ── * BookingConversationMessage (bookingId, SetNull)
Attendee            1 ── * BookingConversationMessage (attendeeId, SetNull)
InboundEmailRecord  1 ── * BookingConversationMessage (inboundEmailId, SetNull)
InboundEmailRecord  * ── 1 Booking / BookingConversation (matched, SetNull)
EventType / User    → allowBookingReplies (setting only, no relation)
```

## State transitions

### Conversation lifecycle

- **Created**: when a booking email is first sent for a booking (or, for a seated slot, when the first seat's email is sent). Token generated once.
- **Attached**: each new booking in the same seated slot is attached to the existing conversation.
- **Detached**: a booking deleted or moved out of the slot sets `Booking.conversationId` to null.
- **Deleted**: when no `Booking` refers to it. Its messages cascade. This satisfies "booking deleted removes its conversation and messages" for the non-seated case and "last seat removed" for seated slots (research D-3).

### Inbound email status

```text
(received, authenticated)
   │
   ├─ duplicate providerMessageId ──► no new row; 200 returned (FR-027)
   │
   ▼
QUEUED ──► task runs
   │
   ├─ auto-generated / bounce / no new text / unknown token & no match / booking replies off ──► IGNORED (ignoredReason set; notice sent where FR-024 applies)
   ├─ processed (message saved; relayed or capped; command outcome stored) ──► PROCESSED
   └─ error after 3 attempts ──► FAILED (error code set)
```

### Message command result

```text
body first word ∈ {CANCEL, CONFIRM, DECLINE} (case-insensitive)?
   │ no ──► command = null, plain message
   │ yes
   ▼
sender permitted for this command? (research D-9, contracts/command-grammar.md)
   │ no  ──► command = null, treated as a message (FR-010), commandResult = NOT_APPLICABLE
   │ yes
   ▼
effect applied via existing services
   ├─ success ──► commandResult = APPLIED
   └─ refused / failed ──► commandResult = FAILED, commandFailureReason set; sender notified (FR-023)
```

Note on FR-010 versus the stored `command` field: a command from a non-permitted sender is handled as a message, so its `command` field is stored as null and the message is saved and relayed normally. The original keyword remains visible in the body.

## Derived views (not stored)

- **Conversation panel**: the last N messages of a conversation, filtered to what the viewer may see. For attendees, it is the messages of their conversation with roster rules applied (FR-037, FR-015). Built by a repository read with `select` and mapped to `BookingConversationMessageDto`.
- **Daily relay count**: count of `relayed = true` messages for a conversation with `createdAt` in the current UTC day (research D-11).
- **Recipients and roster for a message**: computed by `buildRelayRecipients` from the booking or slot, the sender kind, and `seatsShowAttendees` (research D-10). Not stored.
- **Effective Booking Replies setting**: `host.allowBookingReplies AND (eventType.allowBookingReplies ?? true)` (research D-14).

## Validation summary (from spec)

| Rule | Source |
|---|---|
| One reply address per booking; all booking emails for it share the address | FR-002 |
| Subject ends with `[#<booking number>]` | FR-003 |
| Body at most 10,000 characters, truncated and marked | FR-019 |
| Attachments dropped and counted | FR-018 |
| CANCEL/CONFIRM/DECLINE only as first word, case-insensitive | FR-006 |
| Sender kind from From address only | FR-008 |
| 50 relayed messages per conversation per UTC day | FR-026 |
| Dedupe on provider message id | FR-027 |
| Logs hold no bodies | FR-035 |
| Inbound log kept 30 days | FR-034 |
