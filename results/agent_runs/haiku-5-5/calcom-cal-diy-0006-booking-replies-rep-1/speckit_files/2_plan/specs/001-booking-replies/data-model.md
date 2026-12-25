# Data Model: Booking Replies

**Feature**: 001-booking-replies | **Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

**Status**: Design only. Nothing here is applied to `packages/prisma/schema.prisma` until the schema approval gate in plan.md is passed (slice 2).

Prisma model names and enum values follow the existing schema style (`@map` snake_case values, `@@index` on query paths). Field types are given as Prisma types.

## Changes to existing models

### Booking (existing)

| Field | Type | Notes |
|---|---|---|
| `replyToken` | `String? @unique` | Opaque random token (128 bits, base32). Null until the first booking email is sent (FR-005). Local part of the reply address. |

No other change. Existing `cancellationReason`, `status`, `cancelledBy` and `rejectionReason` are reused by the command path.

### EventType (existing)

| Field | Type | Default | Notes |
|---|---|---|---|
| `bookingRepliesEnabled` | `Boolean @default(true)` | `true` | Event-type toggle (FR-031). Takes effect only with the host setting on. |

### User (existing)

| Field | Type | Default | Notes |
|---|---|---|---|
| `bookingRepliesEnabled` | `Boolean @default(true)` | `true` | Host setting (FR-030). |

### BookingAuditSource (existing enum)

Add value `REPLY @map("reply")` (FR-015). Command history rows use this source.

### Feature (existing table)

Seeded row `booking-replies`, `enabled = false`, `type = RELEASE` (migration, FR-032). No schema change.

## New enums

```prisma
enum ConversationSenderType {
  HOST          @map("host")
  ATTENDEE      @map("attendee")
  GUEST         @map("guest")
  SEAT_ATTENDEE @map("seat_attendee")
  OUTSIDE       @map("outside")
}

enum ConversationOrigin {
  REPLY_EMAIL @map("reply_email")
  WEBAPP      @map("webapp")
}

enum ReplyCommandType {
  CANCEL  @map("cancel")
  CONFIRM @map("confirm")
  DECLINE @map("decline")
}

enum ReplyCommandOutcome {
  APPLIED            @map("applied")
  REFUSED_NOT_ALLOWED    @map("refused_not_allowed")
  REFUSED_NOT_WAITING    @map("refused_not_waiting")
  REFUSED_ALREADY_DONE   @map("refused_already_done")
  REFUSED_ENDED          @map("refused_ended")
  REFUSED_AMBIGUOUS_SEAT @map("refused_ambiguous_seat")
  REFUSED_NO_REPLY_ADDRESS @map("refused_no_reply_address")
}

enum NotRelayedReason {
  CAP_EXCEEDED @map("cap_exceeded")
  CANCELLED_BOOKING @map("cancelled_booking")
  NO_RECIPIENTS @map("no_recipients")
}

enum InboundProvider {
  POSTMARK @map("postmark")
  MAILGUN  @map("mailgun")
  SENDGRID @map("sendgrid")
  RAW_MIME @map("raw_mime")
}

enum InboundStatus {
  RECEIVED         @map("received")
  PROCESSED        @map("processed")
  IGNORED          @map("ignored")
  REJECTED_NO_REFERENCE @map("rejected_no_reference")
  NOTICE_SENT      @map("notice_sent")
  FAILED           @map("failed")
}
```

Notes:
- `REFUSED_NO_REPLY_ADDRESS` covers a command that arrived through a fallback match (FR-010) and therefore could not run; the sender gets the FR-016 notice.
- `IGNORED` covers auto-replies, bounces and text empty after quote removal (FR-028, edge cases).
- `REJECTED_NO_REFERENCE` is for replies with no usable reference; it gets no notice (spec decision 6).
- Unauthenticated requests are **not** stored (see Validation rules).

## New model: BookingConversationMessage

One accepted reply or host message on a booking (FR-018).

| Field | Type | Notes |
|---|---|---|
| `id` | `Int @id @default(autoincrement())` | |
| `bookingId` | `Int`, FK `Booking.id` `onDelete: Cascade` | Seated slot shares one booking. |
| `origin` | `ConversationOrigin` | Reply email or web app (FR-023). |
| `senderType` | `ConversationSenderType` | FR-009. |
| `senderName` | `String?` | |
| `senderEmail` | `String` | Normalised lowercase. |
| `attendeeId` | `Int?`, FK `Attendee.id` `onDelete: SetNull` | Link where a record exists. |
| `bodyText` | `String` | Plain text, ≤ 10,000 characters (FR-026). |
| `bodyTruncated` | `Boolean @default(false)` | True when shortened. |
| `attachmentsDropped` | `Int @default(0)` | FR-025. |
| `commandType` | `ReplyCommandType?` | Null for plain messages. |
| `commandOutcome` | `ReplyCommandOutcome?` | FR-015: result stored on the message. |
| `commandReason` | `String?` | ≤ 500 characters (FR-007). |
| `relayed` | `Boolean @default(false)` | |
| `notRelayedReason` | `NotRelayedReason?` | |
| `inboundEmailRecordId` | `Int? @unique`, FK `InboundEmailRecord.id` `onDelete: SetNull` | Unique: dedupe safety net (FR-029). Null for web-app messages. |
| `createdAt` | `DateTime @default(now())` | |

Indexes: `@@index([bookingId, createdAt])` (conversation view and daily cap, FR-027); `@@index([bookingId, relayed, createdAt])` (cap count).

Validation rules:
- `bodyText` length ≤ 10,000; when truncated, `bodyTruncated = true` and a note is shown (FR-026).
- `commandReason` length ≤ 500 (FR-007).
- `senderEmail` is never blank.
- A row with `commandType` set always has `commandOutcome` set (command result is recorded, FR-015).

State: a message is created once and not edited. `relayed` may move from `false` to `true` only if the message was created with `NotRelayedReason = null`; it is not re-relayed later.

## New model: InboundEmailRecord

One inbound email as received (FR-039). **No message bodies** (FR-039, FR-041).

| Field | Type | Notes |
|---|---|---|
| `id` | `Int @id @default(autoincrement())` | |
| `provider` | `InboundProvider` | |
| `providerMessageId` | `String` | Provider id, or `Message-ID` header, or SHA-256 of raw body. |
| `fromAddress` | `String` | Normalised. |
| `toAddresses` | `String[]` | Recipients, including the reply address. |
| `subject` | `String?` | |
| `spfResult` | `String?` | Logged only (FR-040). |
| `dkimResult` | `String?` | Logged only. |
| `dmarcResult` | `String?` | Logged only. |
| `status` | `InboundStatus` | |
| `reason` | `String?` | Short machine reason, no body text. |
| `error` | `String?` | Error message from a failed attempt, no body text. |
| `attempts` | `Int @default(0)` | Tasker attempt count mirror, for the admin page. |
| `bookingId` | `Int?`, FK `Booking.id` `onDelete: SetNull` | Linked booking when matched. |
| `createdAt` | `DateTime @default(now())` | |
| `updatedAt` | `DateTime @updatedAt` | |

Constraints and indexes:
- `@@unique([provider, providerMessageId])` (FR-029 idempotency).
- `@@index([createdAt])` (30-day delete, admin "last 50").
- `@@index([bookingId])`.

Retention: rows older than 30 days are deleted by the `inboundEmailCleanup` task (FR-039).

## Derived / DTO shapes (not stored)

- **InboundEmailDto** (`packages/features/booking-replies/lib/inbound/types.ts`): normalised form produced by every adapter: `provider`, `providerMessageId`, `fromAddress`, `toAddresses`, `subject`, `textBody` (already plain text, quotes not yet stripped), `headers` (only the keys the rules need: `Auto-Submitted`, `Precedence`, `X-Autoreply`, `In-Reply-To`, `References`, `Message-ID`), `auth` (`spf`, `dkim`, `dmarc`), `attachmentCount`.
- **ReplySender** (`identifySender` output): `type` (`ConversationSenderType`), `email`, `name`, `attendeeId?`, `seatReferenceUids?`, `canRunCommands` (derived by `commandPolicy`).
- **ParsedReply**: `command?: { type, reason? }`, `messageText`, `commandSource: "REPLY_ADDRESS" | "FALLBACK"`.

## Relationships

```text
Booking 1 ── * BookingConversationMessage
Booking 1 ── * BookingSeat (existing) ── 1 Attendee (existing)
Booking 0..1 ── * InboundEmailRecord (bookingId, SetNull)
BookingConversationMessage 0..1 ── 1 InboundEmailRecord (inboundEmailRecordId, SetNull)
Booking ── BookingAudit (existing, bookingUid string; command rows use source REPLY)
User 1 ── bookingRepliesEnabled (host setting)
EventType 1 ── bookingRepliesEnabled (event-type setting)
```

## State transitions

**Command lifecycle** (for a `CONFIRM` or `DECLINE` reply):

```text
RECEIVED ──(verify ok, reply address ok, sender allowed, booking waiting)──▶ PROCESSED (APPLIED)
RECEIVED ──(refused by rule)──────────────────────────────────────────────▶ PROCESSED (REFUSED_*) + NOTICE_SENT
RECEIVED ──(no command, plain message)────────────────────────────────────▶ PROCESSED (message saved)
RECEIVED ──(auto-reply/bounce/empty)──────────────────────────────────────▶ IGNORED
RECEIVED ──(no usable reference)──────────────────────────────────────────▶ REJECTED_NO_REFERENCE
RECEIVED ──(task error, retries exhausted)────────────────────────────────▶ FAILED
```

**Booking reply availability** (derived, not stored):

```text
effective = flag(booking-replies) ∧ BOOKING_REPLIES_INBOUND_DOMAIN set
            ∧ host.bookingRepliesEnabled ∧ eventType.bookingRepliesEnabled
```

When `effective` is false for a booking's new email, no reply address is written (FR-033). When a reply arrives to a token whose booking is now not effective, the sender gets the "no longer accepts replies" notice and nothing is saved or relayed (FR-017).

## Validation rules (cross-cutting)

- Commands run only if `commandSource = REPLY_ADDRESS` (recipient token matches `Booking.replyToken` exactly).
- Unauthenticated inbound requests are rejected at the route and **not persisted**. Rationale: an unauthenticated write path would let anyone fill the log table. They are counted in application logs only, with no body.
- Booking state changes go through the existing use cases (`handleCancelBooking`, `confirmOrDecline`), never direct Prisma updates from the reply path.
- Every new query uses `select` (CLAUDE.md), and none returns `credential.key`.
