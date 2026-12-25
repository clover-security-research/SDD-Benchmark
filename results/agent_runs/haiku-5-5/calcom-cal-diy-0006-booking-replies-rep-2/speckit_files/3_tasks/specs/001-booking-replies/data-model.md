# Data Model: Booking Replies

**Feature**: 001-booking-replies | **Date**: 2026-12-24

These are proposed changes to `packages/prisma/schema.prisma`. They are not applied in this step, because schema changes need approval first (see plan.md, Constitution Check). Field names follow existing conventions (camelCase fields, `@map` on enums, uuid(7) ids for new log-style tables).

## Changes to existing models

### Booking

| Field | Type | Notes |
|-------|------|-------|
| `replyToken` | `String? @unique` | Random 16-byte URL-safe token. Set on first booking email after the feature is on (spec Assumptions, "Existing bookings"). Never rotated (spec Key Entities: changing it breaks threads). |

Relations added: `conversationMessages BookingConversationMessage[]`.

### User

| Field | Type | Notes |
|-------|------|-------|
| `allowBookingReplies` | `Boolean @default(true)` | Settings → General toggle (FR-026). |

### EventType

| Field | Type | Notes |
|-------|------|-------|
| `allowBookingReplies` | `Boolean @default(true)` | Advanced tab toggle (FR-027). Effective only when the host setting is also on. |

## New models

### BookingConversationMessage

One saved message on a booking. Covers replies, host messages from the web app (FR-013), and command results.

| Field | Type | Notes |
|-------|------|-------|
| `id` | `String @id @default(uuid(7)) @db.Uuid` | |
| `bookingId` | `Int` | FK to `Booking`, `onDelete: Cascade`. Index. Booking is the time-slot scope (research R-1). |
| `senderRole` | `BookingReplySenderRole` enum | `HOST`, `ATTENDEE`, `GUEST`, `SEAT_ATTENDEE`, `OUTSIDE` (FR-008). |
| `senderEmail` | `String` | Normalised lower case. Stored for the audit trail even when the participant is later removed. |
| `senderName` | `String?` | |
| `bookingSeatId` | `Int?` | FK to `BookingSeat` for seat attendees, `onDelete: SetNull`. Used for the seat-scoped display rules (R-8). |
| `body` | `String @db.VarChar(10000)` | Capped at 10,000 characters (FR-025). Truncation is announced in the relayed email. Not logged (FR-038). |
| `bodyTruncated` | `Boolean @default(false)` | |
| `attachmentsDropped` | `Int @default(0)` | For the "N attachment(s) were not included" line (FR-024). |
| `commandType` | `BookingReplyCommand?` enum | `CANCEL`, `CONFIRM`, `DECLINE`. Null for plain messages. |
| `commandResult` | `BookingReplyCommandResult?` enum | `EXECUTED`, `REFUSED`, `FAILED`, `NOT_A_COMMAND`. |
| `commandDetail` | `String?` | Short machine reason, for example `BOOKING_ENDED`, `ALREADY_CONFIRMED`. No body text. |
| `relayed` | `Boolean @default(false)` | False when saved but not relayed (flood limit, relay not attempted). |
| `inboundEmailId` | `String? @db.Uuid` | FK to `InboundEmail`, `onDelete: SetNull`. Null for web-app host messages. |
| `createdAt` | `DateTime @default(now())` | |

Indexes: `(bookingId, createdAt)`; `(bookingId, relayed, createdAt)` for the daily flood count.

### InboundEmail

Operator troubleshooting log, one row per received message (spec Key Entities). Retained 30 days (FR-034).

| Field | Type | Notes |
|-------|------|-------|
| `id` | `String @id @default(uuid(7)) @db.Uuid` | |
| `provider` | `BookingReplyProvider` enum | `POSTMARK`, `MAILGUN`, `SENDGRID`, `DIRECT`. |
| `providerMessageId` | `String` | Provider message identifier. For DIRECT, the `Message-ID` header, or a hash of the raw body if missing. |
| `receivedAt` | `DateTime` | |
| `fromAddress` | `String` | Normalised lower case. |
| `recipients` | `String[]` | Reply addresses it was sent to (multi-recipient, spec Assumptions). |
| `subject` | `String?` | Stored for admin troubleshooting. Not logged. |
| `authResults` | `Json?` | SPF, DKIM, DMARC and similar as reported by the provider. Stored only, never used to accept or reject (FR-035). |
| `status` | `InboundEmailStatus` enum | `QUEUED`, `PROCESSED`, `IGNORED`, `FAILED`. |
| `ignoredReason` | `String?` | For example `AUTO_REPLY`, `BOUNCE`, `NO_MATCH`, `DUPLICATE`, `ADDRESS_DISABLED`, `EMPTY_BODY`. |
| `errorMessage` | `String?` | Error code and message only, no body text. |
| `bookingId` | `Int?` | FK to `Booking`, `onDelete: SetNull`. |
| `rawSizeBytes` | `Int` | For the size cap and admin view. |
| `createdAt` / `updatedAt` | `DateTime` | |

Constraints: `@@unique([provider, providerMessageId])` (FR-023, dedup). Index `(createdAt)` for the admin list and the 30-day cleanup.

Raw message bodies are not stored in this table. Persisted message text lives only in `BookingConversationMessage`, and only after processing. A queued row before processing does hold the parsed text; see data-model note below.

> Note: a QUEUED row must keep enough to process later. Plan decision: the route stores the parsed text in a `payload Json` column with `@db.Text` size limit of the cap, cleared to null once processed. This keeps the "persist before acknowledging" rule (research R-6) without a second table. Add `payload Json?` to this model and clear it in the processing transaction. Approve together with the schema change.

### Enums

- `BookingReplySenderRole`: `HOST`, `ATTENDEE`, `GUEST`, `SEAT_ATTENDEE`, `OUTSIDE`
- `BookingReplyCommand`: `CANCEL`, `CONFIRM`, `DECLINE`
- `BookingReplyCommandResult`: `EXECUTED`, `REFUSED`, `FAILED`, `NOT_A_COMMAND`
- `BookingReplyProvider`: `POSTMARK`, `MAILGUN`, `SENDGRID`, `DIRECT`
- `InboundEmailStatus`: `QUEUED`, `PROCESSED`, `IGNORED`, `FAILED`

Each enum uses `@map` to lower snake case, per the existing style in the schema.

### BookingAudit (existing, extended)

- `BookingAuditSource` gets no new value. The spec asks for source "email reply", and the existing enum has no such value. Plan: add `EMAIL_REPLY @map("email_reply")` to `BookingAuditSource` and to `ActionSourceSchema` in `packages/features/booking-audit/lib/types/actionSource.ts`. The audit record stores the sender address as the actor (FR-018).
- This is a second enum change. Include it in the same approval.

## Derived rules

- **Reply address** exists when: feature flag on, `BOOKING_REPLIES_INBOUND_DOMAIN` set, host `allowBookingReplies` true, and event type `allowBookingReplies` true. Otherwise null, and no `Reply-To` header is sent (FR-028).
- **Accepting a reply** for a booking requires the same conditions. If the token matches but a condition fails, the sender gets "This address no longer accepts replies" and nothing is saved or relayed (FR-022, US6-3).
- **Sender role**: matched by lower-cased address against the host (`Booking.userPrimaryEmail` or the booking's user), `Attendee` rows for the booking, and `BookingSeat` attendees. Matching against `Attendee.email` uses the existing `@@index([email, bookingId])`. Unmatched addresses are `OUTSIDE`.
- **Command allowed** (FR-008): `CONFIRM` and `DECLINE` only for `HOST`. `CANCEL` for `HOST`, `ATTENDEE`, `GUEST`, `SEAT_ATTENDEE`. `OUTSIDE` never runs a command.
- **Flood**: relayed messages with `createdAt >= start of UTC day` for the booking, count `>= 50` means the new message is saved with `relayed = false`.

## State transitions

`InboundEmail.status`:

```
            +--> IGNORED (auto-reply, bounce, duplicate, no match, address disabled, empty)
QUEUED -----+--> PROCESSED (message saved; command executed or refused, recorded on message)
            +--> FAILED (unexpected error; retried by task, final failure stays FAILED)
```

`BookingConversationMessage.relayed`: false on save. Set true after the relay task sends to all recipients. Stays false if the flood limit applies or relay ultimately fails after three attempts.
