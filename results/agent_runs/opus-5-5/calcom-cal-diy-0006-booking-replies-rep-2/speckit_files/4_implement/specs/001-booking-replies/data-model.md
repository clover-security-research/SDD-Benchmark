# Data Model: Booking Replies

**Feature**: `001-booking-replies` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All persistent changes go in `packages/prisma/schema.prisma` with one migration, `packages/prisma/migrations/<timestamp>_add_booking_replies/migration.sql`. A second migration, `<timestamp>_seed_booking_replies_feature`, seeds the feature flag. The naming and `onDelete: Cascade` conventions follow existing booking child tables (`BookingInternalNote`, `BookingSeat`, `schema.prisma:2335,1330`).

Code outside repositories never sees Prisma types. Repositories map rows to the DTOs listed at the end of this document (`data-dto-boundaries.md`).

---

## 1. Changes to existing models

### `User` (`schema.prisma:401`)

| Field | Type | Default | Notes |
|---|---|---|---|
| `bookingRepliesEnabled` | `Boolean` | `true` | Host setting "Let people reply to booking emails" (FR-033). Non-nullable, so existing rows become `true` on migration. |

### `EventType` (`schema.prisma:156`)

| Field | Type | Default | Notes |
|---|---|---|---|
| `bookingRepliesEnabled` | `Boolean` | `true` | Event-type setting "Booking Replies" on the Advanced tab (FR-033). Added to `allManagedEventTypeProps` so managed event types inherit it. |

### `Booking` (`schema.prisma:851`)

New back-relations only, with no new columns: `replyTokens BookingReplyToken[]` and `replyMessages BookingReplyMessage[]`.

### `Attendee` (`schema.prisma:826`)

New back-relation only: `replyTokens BookingReplyToken[]`.

### Enum `BookingAuditSource` (`schema.prisma:2429`)

Adds `EMAIL_REPLY`. It is mirrored in `packages/features/booking-audit/lib/types/actionSource.ts` (both `ActionSourceSchema` and `ValidActionSourceSchema`).

### Enum `BookingAuditAction` (`schema.prisma:2396`)

Adds `EMAIL_REPLY_COMMAND`. The data schema is defined in `EmailReplyCommandAuditActionService` (see §6).

### `Feature` seed

```text
slug: booking-replies   type: OPERATIONAL   enabled: false
description: "Booking Replies: accept email replies to booking emails"
```

The slug is also added to `AppFlags` (`packages/features/flags/config.ts`) and to the client defaults (`apps/web/modules/feature-flags/hooks/useFlags.ts`).

---

## 2. New enums

```text
enum BookingReplyParticipantKind { HOST  ATTENDEE }
  # Stored on tokens. GUEST / SEAT_ATTENDEE are derived at classification time
  # from the Attendee row (booker email vs. guest; BookingSeat present), so a
  # guest later promoted or a seat change never leaves a stale kind on disk.

enum BookingReplySenderKind { HOST  ATTENDEE  GUEST  SEAT_ATTENDEE  OUTSIDE }

enum BookingReplyMatchMethod { REPLY_ADDRESS  SUBJECT_NUMBER  IN_REPLY_TO  PANEL }
  # PANEL = written by the host in the Conversation panel (FR-023).
  # UNMATCHED is only ever a log value (see InboundEmailLog.matchMethod).

enum BookingReplyCommand { CANCEL  CONFIRM  DECLINE }

enum BookingReplyCommandOutcome { PENDING  EXECUTED  REFUSED  FAILED }

enum BookingReplyRefusalReason {
  SENDER_NOT_ALLOWED        # FR-012 matrix
  FALLBACK_MATCH            # D2: command arrived via subject / In-Reply-To
  BOOKING_ENDED
  ALREADY_CANCELLED
  ALREADY_CONFIRMED
  NOT_AWAITING_CONFIRMATION
  CANCELLATION_DISABLED
  REASON_REQUIRED
  SEAT_NOT_FOUND
  UNKNOWN_ERROR
}

enum InboundEmailProvider { POSTMARK  MAILGUN  SENDGRID  MTA }

enum InboundEmailStatus { QUEUED  PROCESSED  IGNORED  FAILED  REJECTED }

enum InboundEmailMatchMethod { REPLY_ADDRESS  SUBJECT_NUMBER  IN_REPLY_TO  UNMATCHED }
```

---

## 3. `BookingReplyToken`: per participant, per booking reply address

Represents the spec entity **Reply address** (FR-002, FR-003).

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `Int` | PK, autoincrement | |
| `token` | `String` | `@unique`, 26 chars | Lowercase base32 of 16 random bytes (128 bits, R2). Never logged (FR-036). |
| `bookingId` | `Int` | FK → `Booking.id`, `onDelete: Cascade` | |
| `participantKind` | `BookingReplyParticipantKind` | | `HOST` or `ATTENDEE`. |
| `attendeeId` | `Int?` | FK → `Attendee.id`, `onDelete: Cascade` | Required iff `participantKind = ATTENDEE`. Enforced in the repository and by a CHECK constraint in the migration. |
| `participantKey` | `String` | | `"host"` or `"attendee:<attendeeId>"`. Exists only to make the unique constraint below work despite NULL `attendeeId` for the host. |
| `createdAt` | `DateTime` | `@default(now())` | |

- **Indexes**: `@@unique([bookingId, participantKey])` (one token per participant per booking, giving stable threading per FR-002) and `@@index([bookingId])`.
- **Lifecycle**: Created lazily by `BookingReplyTokenRepository.findOrCreate({ bookingId, participantKey, ... })`, using `upsert` on the unique key so concurrent sends race safely. Tokens are never rotated. They are deleted with their booking or attendee (cascade). A removed attendee's token therefore disappears, and their later replies become `UNMATCHED` (FR-024 notice) or fall back to subject matching as OUTSIDE.
- **Validation**: `token` matches `^[a-z2-7]{26}$`. The matcher also lowercases before lookup.

---

## 4. `BookingReplyMessage`: one message in a Conversation

Represents the spec entity **Booking Reply Message**.

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `Int` | PK | |
| `uid` | `String` | `@unique`, `@default(uuid())` | Exposed in APIs instead of `id`. |
| `bookingId` | `Int` | FK → `Booking.id`, `onDelete: Cascade` | FR-037: deleted with the booking. This is the booking the message was **routed to**, after reschedule-chain resolution (R5). |
| `senderKind` | `BookingReplySenderKind` | | Result of FR-011 classification. |
| `senderEmail` | `String` | | Bare, lowercased From address. Shown to the host only (FR-021). |
| `senderName` | `String?` | | Participant name **stored on the booking** at the time (D8). `NULL` for OUTSIDE. |
| `senderUserId` | `Int?` | FK → `User.id`, `onDelete: SetNull` | Set for HOST. |
| `senderAttendeeId` | `Int?` | FK → `Attendee.id`, `onDelete: SetNull` | Set for ATTENDEE, GUEST and SEAT_ATTENDEE. |
| `viaTokenId` | `Int?` | FK → `BookingReplyToken.id`, `onDelete: SetNull` | The reply address the email arrived on. `NULL` for fallback matches and PANEL. Used for the audit "which participant's reply address was used" (FR-017). |
| `matchMethod` | `BookingReplyMatchMethod` | | FR-038. |
| `body` | `String` | `@db.Text`, ≤ 10,000 chars | Plain text only (FR-006). Never rendered as HTML. |
| `bodyTruncated` | `Boolean` | `@default(false)` | Shows the "message truncated" note. |
| `droppedAttachmentCount` | `Int` | `@default(0)` | FR-010. |
| `command` | `BookingReplyCommand?` | | Set when the first word was a keyword (FR-007), even if refused. |
| `commandReason` | `String?` | ≤ 500 chars | Reason text for CANCEL/DECLINE. |
| `commandOutcome` | `BookingReplyCommandOutcome?` | | `PENDING` is written **before** execution (idempotency, R11). |
| `refusalReason` | `BookingReplyRefusalReason?` | | Set when `commandOutcome = REFUSED`. |
| `typoSuspected` | `Boolean` | `@default(false)` | D9: a misspelt command was detected and a notice was sent. |
| `visibleToParticipants` | `Boolean` | | `false` for OUTSIDE (D7). Denormalised from `senderKind` so the participant query is a simple filter. |
| `relayed` | `Boolean` | `@default(false)` | `false` when over the 50/day limit (FR-026). Counted for the limit. |
| `dedupeKey` | `String?` | `@unique` | From the inbound email (R11). `NULL` for PANEL messages. |
| `inboundEmailLogId` | `String?` | FK → `InboundEmailLog.id`, `onDelete: SetNull` | Troubleshooting link. Becomes NULL after the 30-day log purge. |
| `createdAt` | `DateTime` | `@default(now())` | |

- **Indexes**: `@@index([bookingId, createdAt])` (Conversation listing and the per-booking 24 h relay count) and `@@index([bookingId, relayed, createdAt])`.
- **State transitions** (command messages only):

```text
             (insert, before calling cancel/confirm)
  ∅ ─────────────────────────────────────────────► PENDING
  PENDING ── cancel/confirm returned ok ─────────► EXECUTED
  PENDING ── permission / state check failed ────► REFUSED  (+ refusalReason)
  PENDING ── unexpected error after 3 attempts ──► FAILED
  REFUSED can also be written directly at insert when the FR-012 matrix forbids the command (no PENDING step).
```

- **Validation rules**:
  - `senderKind = OUTSIDE` ⇒ `visibleToParticipants = false`, `senderName = NULL`, and `commandOutcome ∈ {NULL, REFUSED}`.
  - `matchMethod ∈ {SUBJECT_NUMBER, IN_REPLY_TO}` ⇒ `senderKind = OUTSIDE` (FR-005, D2).
  - `command ∈ {CONFIRM, DECLINE}` with `commandOutcome = EXECUTED` ⇒ `senderKind = HOST` and `viaTokenId` references the host token (FR-012, SC-006). This is asserted in the service and covered by tests.
  - `body` is non-empty after trimming. Empty replies are never saved (edge case).

---

## 5. `BookingReplyDelivery`: per-recipient relay record (idempotent relay)

Supports FR-019 (one email per recipient) and FR-027 (no duplicate relays on retry). It is not a spec entity; it exists for idempotency.

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `Int` | PK | |
| `messageId` | `Int` | FK → `BookingReplyMessage.id`, `onDelete: Cascade` | |
| `recipientKey` | `String` | | `"host"` or `"attendee:<id>"`. |
| `status` | `String` | `"SENT"` \| `"FAILED"` | |
| `createdAt` | `DateTime` | `@default(now())` | |

- **Indexes**: `@@unique([messageId, recipientKey])`.
- It stores no email address. Recipient addresses are resolved from the booking at send time.

---

## 6. `InboundEmailLog`: troubleshooting record of one delivery

Represents the spec entity **Inbound Email Log entry** (FR-035).

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `String` | PK, `@default(uuid(7))` | Time-ordered, so it pages naturally by recency. |
| `provider` | `InboundEmailProvider` | | |
| `receivedAt` | `DateTime` | `@default(now())` | |
| `providerRequestId` | `String?` | | Mailgun `token` / Postmark `MessageID` / SendGrid & MTA: `NULL`. Used for Mailgun replay rejection. |
| `messageIdHeader` | `String?` | | RFC 5322 `Message-ID` of the inbound email. |
| `dedupeKey` | `String?` | | R11. Not unique here: duplicates are logged as their own `IGNORED` rows. |
| `fromAddress` | `String?` | | Shown on the admin page. Purged after 30 days. |
| `fromAddressHash` | `String?` | | sha256(lowercased address). Used by the rate-limit counts. |
| `recipients` | `String[]` | | To + Cc + envelope recipients. **Tokens are masked** (`reply+abcd…@domain`) before storing (FR-036). |
| `subject` | `String?` | ≤ 998 chars | |
| `authResults` | `Json?` | | `{ spf?, dkim?, dmarc?, raw? }` from provider fields or the `Authentication-Results` header. **Never used for decisions** (FR-013). |
| `status` | `InboundEmailStatus` | | See transitions. |
| `statusReason` | `String?` | | Reason code: `DUPLICATE`, `AUTO_REPLY`, `EMPTY_AFTER_STRIP`, `SENDER_RATE_LIMIT`, `BOOKING_RELAY_LIMIT`, `INACTIVE`, `UNMATCHED`, `BAD_CREDENTIAL`, `STALE_SIGNATURE`, `REPLAYED`, `PARSE_ERROR`. |
| `matchMethod` | `InboundEmailMatchMethod?` | | FR-038. |
| `matchedBookingId` | `Int?` | **no FK** (soft reference) | Kept even if the booking is deleted, so the log stays coherent for its 30 days. Booking deletion does not cascade here, but rows age out. |
| `noticeSent` | `Boolean` | `@default(false)` | Counted for the per-sender notice limit. |
| `error` | `String?` | ≤ 1,000 chars | Error class and message only. Never a body or a credential. |
| `attempts` | `Int` | `@default(0)` | Mirrors task attempts. |

- **Indexes**: `@@index([receivedAt])` (admin "last 50" and the 30-day purge), `@@index([fromAddressHash, receivedAt])` (rate limits), and `@@unique([provider, providerRequestId])` (Mailgun replay; NULLs are distinct in Postgres).
- **The body is never stored** (FR-034, FR-035). The normalised content needed for processing travels only in the `Task.payload` of the `bookingReplyInbound` task, which is deleted by the existing task cleanup.

**State transitions**

```text
  (request rejected at the edge: bad/missing credential, stale/replayed signature)
  ∅ ──► REJECTED                                   (terminal; no task queued)

  ∅ ──► QUEUED ──► PROCESSED                        (message saved and/or command handled, notice possibly sent)
             │──► IGNORED  (DUPLICATE | AUTO_REPLY | EMPTY_AFTER_STRIP | SENDER_RATE_LIMIT
             │              | INACTIVE + notice | UNMATCHED + notice)
             └──► FAILED   (3 task attempts exhausted; error recorded)

  DUPLICATE detected at the edge ──► a separate row: IGNORED/DUPLICATE (no task queued)
```

- **Retention**: rows with `receivedAt < now() − 30 days` are deleted by `/api/cron/booking-replies-cleanup` (FR-035).

---

## 7. Audit data (`BookingAudit`, existing table)

The new action `EMAIL_REPLY_COMMAND` stores a versioned `data` payload validated by `EmailReplyCommandAuditActionService`:

```text
v1 {
  command:              "CANCEL" | "CONFIRM" | "DECLINE"
  outcome:              "EXECUTED" | "REFUSED" | "FAILED"
  refusalReason?:       BookingReplyRefusalReason
  senderEmail:          string            # the From address (FR-017)
  senderKind:           BookingReplySenderKind
  replyAddressParticipant: "host" | "attendee:<id>" | null   # whose reply address was used; null for fallback
  reason?:              string            # cancellation / rejection reason text
  messageUid:           string            # BookingReplyMessage.uid
}
source = EMAIL_REPLY
```

The actor is chosen by sender kind: HOST → `makeUserActor(ownerUuid)`; ATTENDEE, GUEST and SEAT_ATTENDEE → `makeAttendeeActor(attendeeId)`; OUTSIDE → `makeGuestActor({ email })`.

---

## 8. Application DTOs (no Prisma types outside repositories)

DTOs live in `packages/lib/dto/` (per `data-dto-boundaries.md`). They use string-literal unions, not Prisma enums.

| DTO | Shape (abridged) | Producer → Consumer |
|---|---|---|
| `BookingReplyTokenDto` | `{ id, token, bookingId, participantKind: "HOST"\|"ATTENDEE", attendeeId: number\|null }` | `BookingReplyTokenRepository` → services |
| `BookingReplyMessageDto` | all §4 fields, with enums as string unions | `BookingReplyMessageRepository` → `ConversationService` |
| `ConversationMessageViewDto` | `{ uid, senderLabel, senderEmail?: string, isOwn: boolean, body, bodyTruncated, droppedAttachmentCount, command?, commandOutcome?, refusalReason?, createdAt: string }` | `ConversationService` (after `visibility.ts`) → tRPC → React. `senderEmail` is present only when the viewer may see it (FR-021). |
| `ConversationViewDto` | `{ bookingUid, bookingNumber, participantLine: { host: string, others: string[] \| { count: number } }, messages: ConversationMessageViewDto[], acceptingReplies: boolean }` | `ConversationService` → tRPC → React |
| `InboundEmailLogEntryDto` | `{ id, provider, receivedAt, fromAddress, subject, status, statusReason, matchMethod, matchedBookingId }` (no body, no tokens) | `InboundEmailLogRepository` → admin tRPC |
| `InboundEmail` (internal) | see [contracts/inbound-webhooks.md](./contracts/inbound-webhooks.md) §4 | route normaliser → task payload → `InboundReplyProcessor` |

---

## 9. Relationships overview

```text
User 1───* Booking 1───* Attendee 1───0..1 BookingSeat
  │           │  │            │
  │           │  └──* BookingReplyToken *──0..1┘ (attendeeId)
  │           │
  │           └──* BookingReplyMessage 1───* BookingReplyDelivery
  │                     │  ├─0..1 BookingReplyToken (viaTokenId)
  └─0..*────────────────┘  └─0..1 InboundEmailLog (inboundEmailLogId)
     (senderUserId)

InboundEmailLog ··· matchedBookingId (soft ref, no FK)
BookingAudit    ··· bookingUid       (soft ref, existing design)
```
