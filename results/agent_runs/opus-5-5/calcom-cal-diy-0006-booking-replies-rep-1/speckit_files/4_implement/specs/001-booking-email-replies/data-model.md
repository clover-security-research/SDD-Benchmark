# Phase 1 Data Model: Booking Replies

**Feature**: `001-booking-email-replies` | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All persistent changes go into `packages/prisma/schema.prisma`, as one migration named `add_booking_replies`. The `booking-replies` feature flag is seeded by a separate migration, `seed_booking_replies_feature`. Only repositories under `packages/features/booking-replies/repositories/` touch these models, and every query uses `select`.

---

## New enums

```prisma
enum BookingReplySenderRole {
  HOST      @map("host")
  ATTENDEE  @map("attendee")   // booker / seat attendee
  GUEST     @map("guest")      // additional attendee row that is not the seat/booking owner
  OUTSIDE   @map("outside")
  SYSTEM    @map("system")     // command result lines, notices shown in the Conversation
}

enum BookingReplyMatchedBy {
  TOKEN          @map("token")
  BOOKING_NUMBER @map("booking_number")
  THREAD         @map("thread")
  WEB            @map("web")      // posted from the Conversation panel by the signed-in host
}

enum BookingReplyMessageKind {
  MESSAGE @map("message")
  COMMAND @map("command")
}

enum BookingReplyCommand {
  CANCEL  @map("cancel")
  CONFIRM @map("confirm")
  DECLINE @map("decline")
}

enum BookingReplyCommandResult {
  EXECUTED               @map("executed")
  CONFIRMATION_REQUESTED @map("confirmation_requested")
  REFUSED                @map("refused")              // business rule (ended, disabled, already…)
  NOT_PERMITTED          @map("not_permitted")        // sender lacks the right → treated as message
}

enum BookingReplyRelayStatus {
  PENDING             @map("pending")
  RELAYED             @map("relayed")
  HOST_ONLY           @map("host_only")
  SKIPPED_DAILY_LIMIT @map("skipped_daily_limit")
  NOT_RELAYED         @map("not_relayed")              // command result lines
  FAILED              @map("failed")
}

enum InboundEmailChannel {
  POSTMARK @map("postmark")
  MAILGUN  @map("mailgun")
  SENDGRID @map("sendgrid")
  MTA      @map("mta")
}

enum InboundEmailStatus {
  QUEUED    @map("queued")
  PROCESSED @map("processed")
  IGNORED   @map("ignored")
  FAILED    @map("failed")
}

enum PendingReplyActionType {
  CANCEL  @map("cancel")
  CONFIRM @map("confirm")
  DECLINE @map("decline")
}
```

Existing enum change:

```prisma
enum BookingAuditSource {
  ...existing values
  EMAIL_REPLY @map("email_reply")
}
```

`ActionSourceSchema` and `ValidActionSourceSchema` in `packages/features/booking-audit/lib/types/actionSource.ts` both gain `"EMAIL_REPLY"`.

---

## BookingReplyAddress (the spec's "Booking reply address")

| Field | Type | Notes |
|---|---|---|
| `id` | `Int @id @default(autoincrement())` | |
| `bookingId` | `Int @unique` | FK → `Booking.id`, `onDelete: Cascade`. One per booking, so one per seated slot (FR-002). |
| `token` | `String @unique` | 20 lowercase base32 characters (100 bits) from CSPRNG. Contains nothing derived from the booking. |
| `threadKey` | `String @unique` | 16 lowercase base32 characters. Used only in outgoing `Message-ID` (research R6). Never accepted as a token. |
| `createdAt` | `DateTime @default(now())` | |

- **Lifecycle**: created lazily by an upsert on `bookingId` the first time an enabled email is sent (FR-003). When the booking is deleted, the row is deleted with it, and replies to the old token get the "no longer accepts replies" notice.
- **Validation**: `token` must match `^[a-z2-7]{20}$`. Inbound lookup is case-insensitive, because some clients lowercase the address while others keep its case.

## BookingReplyMessage (the spec's "Booking reply message")

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid(7)) @db.Uuid` | Time-sortable. |
| `bookingId` | `Int` | FK → `Booking.id`, `onDelete: Cascade`. |
| `kind` | `BookingReplyMessageKind` | |
| `senderRole` | `BookingReplySenderRole` | HOST wins when an address matches both host and attendee. |
| `senderEmail` | `String` | Lower-cased. |
| `senderName` | `String` | Cleaned display name (research R19). |
| `senderUserId` | `Int?` | Set for HOST, with no FK, so the row survives user deletion. |
| `attendeeId` | `Int?` | Sender's attendee row, with no FK. Rows survive attendee removal; visibility then falls back to host-only. |
| `bookingSeatId` | `Int?` | Seat group of the sender on seated events (FR-021). |
| `senderVerified` | `Boolean` | FR-008. Always `true` for `WEB`. |
| `matchedBy` | `BookingReplyMatchedBy` | |
| `body` | `String @db.Text` | Plain text, ≤ 10,000 characters plus a truncation note. Empty for SYSTEM lines whose text comes from i18n. |
| `omittedAttachmentCount` | `Int @default(0)` | Rendered as "N attachment(s) not included". |
| `command` | `BookingReplyCommand?` | Set when `kind = COMMAND`. |
| `commandReason` | `String?` | Rest of the first line for CANCEL/DECLINE. |
| `commandResult` | `BookingReplyCommandResult?` | |
| `commandResultDetail` | `String?` | i18n key of the reason, e.g. `booking_reply_refused_cancel_disabled`. |
| `hostOnly` | `Boolean @default(false)` | Computed at save time from FR-020 / FR-021 / FR-022, and frozen. |
| `relayStatus` | `BookingReplyRelayStatus @default(PENDING)` | |
| `relayedTo` | `Json @default("[]")` | Array of `sha256(lower(email))` already delivered, so a retry never double-sends. |
| `relayedAt` | `DateTime?` | Used for the daily cap (FR-030). |
| `inboundMessageIdHash` | `String? @unique` | FR-031 final guard. `null` for WEB posts. |
| `inboundEmailLogId` | `String? @db.Uuid` | Soft link to the log row (the log is purged after 30 days). |
| `createdAt` | `DateTime @default(now())` | |

Indexes: `@@index([bookingId, createdAt])` (panel listing and daily cap), `@@index([bookingId, bookingSeatId])`.

**State transitions (`relayStatus`)**:

```
PENDING ──(visibility says host-only)──────────▶ HOST_ONLY ──(after host relay)── stays HOST_ONLY, relayedAt set
PENDING ──(≥50 relays today, UTC)──────────────▶ SKIPPED_DAILY_LIMIT
PENDING ──(all recipients delivered)───────────▶ RELAYED
PENDING ──(retries exhausted)──────────────────▶ FAILED
(kind=COMMAND with commandResult≠NOT_PERMITTED) ─▶ NOT_RELAYED   (commands are not relayed as messages; their effects send the usual emails)
```

A command from a sender without the right (`NOT_PERMITTED`) is relayed as a message under the normal rules (FR-011). Its relay email shows the text but no action links.

## InboundEmailLog (the spec's "Inbound email log entry")

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid(7)) @db.Uuid` | |
| `channel` | `InboundEmailChannel` | |
| `receivedAt` | `DateTime @default(now())` | |
| `fromAddress` | `String` | Header From, lower-cased. |
| `toAddresses` | `String[]` | To, Cc, and the envelope recipient. |
| `subject` | `String` | Truncated to 255 characters. |
| `messageIdHash` | `String?` | SHA-256 of the normalised Message-ID (or of the fallback fingerprint). Indexed. |
| `providerNonce` | `String? @unique` | `mailgun:<token>`, for replay refusal (FR-039). |
| `authResults` | `Json` | `{ verified, dmarc, spf, dkim, raw }`. `raw` holds only authentication header values, never the body. |
| `status` | `InboundEmailStatus @default(QUEUED)` | |
| `statusReason` | `String?` | e.g. `auto_reply`, `duplicate`, `empty`, `unmatched`, `disabled`, `daily_relay_limit`, `worker_lost`. |
| `bookingId` | `Int?` | Soft reference with no FK, so the log survives booking deletion. |
| `matchedBy` | `BookingReplyMatchedBy?` | |
| `error` | `String?` | Truncated to 1,000 characters, and must not contain body text. |
| `attempts` | `Int @default(0)` | |
| `updatedAt` | `DateTime @updatedAt` | |

- Indexes: `@@index([receivedAt])` (admin list and retention), `@@index([messageIdHash])`, `@@index([status, receivedAt])` (stale-queued sweep).
- **No body column** (FR-036). Rows older than 30 days are deleted by the cleanup cron.

**State transitions**:

```
QUEUED ─▶ PROCESSED   (message saved and/or command handled, or a notice sent for unmatched/disabled)
QUEUED ─▶ IGNORED     (auto-reply, duplicate, empty after stripping)
QUEUED ─▶ FAILED      (retries exhausted, or swept after 15 min as worker_lost)
```

Unmatched or disabled replies end as `PROCESSED`, with `statusReason = unmatched|disabled`, because a notice was handled. The admin list shows `statusReason` next to `status`.

## PendingReplyAction (the spec's "Pending reply action")

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid(7)) @db.Uuid` | |
| `tokenHash` | `String @unique` | SHA-256 of a 32-byte random URL token. The token itself is never stored. |
| `bookingId` | `Int` | FK → `Booking.id`, `onDelete: Cascade`. |
| `action` | `PendingReplyActionType` | |
| `reason` | `String?` | |
| `actorRole` | `BookingReplySenderRole` | `HOST` or `ATTENDEE`/`GUEST` (CANCEL only). |
| `attendeeId` | `Int?` | For attendee CANCEL. Used to look up `seatReferenceUid` at execution time. |
| `recipientEmail` | `String` | The address on record the link was sent to (FR-012). |
| `sourceMessageId` | `String @db.Uuid` | The `BookingReplyMessage` that requested it. |
| `expiresAt` | `DateTime` | `createdAt + 72h`. |
| `usedAt` | `DateTime?` | Set by a conditional update `WHERE usedAt IS NULL AND expiresAt > now()`. |
| `createdAt` | `DateTime @default(now())` | |

- Index: `@@index([expiresAt])`.
- **Validation and rules**:
  - CONFIRM and DECLINE require `actorRole = HOST`.
  - CANCEL requires `HOST`, `ATTENDEE` or `GUEST`.
  - At execution time all business rules run again, through the same executor, against the current booking state.

## BookingReplyNoticeThrottle (supports FR-029)

| Field | Type | Notes |
|---|---|---|
| `scopeKey` | `String` | `booking:<bookingId>` or `token:<sha256(token)>` for unknown tokens. |
| `recipientHash` | `String` | `sha256(lower(email))`. |
| `lastSentAt` | `DateTime` | |

- `@@id([scopeKey, recipientHash])`, `@@index([lastSentAt])`.
- The atomic conditional upsert is described in research R13. Rows older than 30 days are purged.

## Changes to existing models

| Model | Change | Notes |
|---|---|---|
| `User` | `bookingRepliesEnabled Boolean @default(true)` | FR-032, "Let people reply to booking emails". |
| `EventType` | `bookingRepliesEnabled Boolean @default(true)` | FR-033. Added to `allManagedEventTypeProps`, so managed event types inherit it. |
| `Booking` | back-relations `bookingReplyAddress BookingReplyAddress?`, `bookingReplyMessages BookingReplyMessage[]`, `pendingReplyActions PendingReplyAction[]` | Relations only, no columns. |
| `BookingAuditSource` | `EMAIL_REPLY` | research R9 / R10. |

The `booking-replies` feature flag is a seeded `Feature` row: `OPERATIONAL`, `enabled = false`.

---

## Non-persistent domain types (`packages/features/booking-replies/lib/types.ts`)

These are zod schemas plus inferred types. DTOs use string-literal unions so they don't depend on the ORM, as `agents/rules/data-dto-boundaries.md` requires.

- **`InboundEmail`**: the normalised form every channel produces (FR-037). Full schema in [contracts/inbound-channels.md](./contracts/inbound-channels.md#normalised-inboundemail).
- **`SenderClassification`**: `{ role: "HOST"|"ATTENDEE"|"GUEST"|"OUTSIDE"; userId?; attendeeId?; bookingSeatId?; seatReferenceUid?; recordEmail?; verified: boolean }`.
- **`ParsedReply`**: `{ text: string; truncated: boolean; omittedAttachmentCount: number; command?: { type: "CANCEL"|"CONFIRM"|"DECLINE"; reason?: string }; nearMissKeyword?: string }`.
- **`ConversationMessageDto`**: what the panels receive, already filtered by visibility.
  - Fields: `{ id; kind; senderRole; senderDisplay; senderEmail?; body; omittedAttachmentCount; command?; commandResult?; commandResultDetail?; senderVerified; createdAt }`.
  - `senderEmail` is included only when the viewer may see it under FR-021.
- **`ConversationParticipantsDto`**: `{ host: { name; email }; attendees: { name; email }[] | null; attendeeCount: number; viewerIsLimitedToHost: boolean }`. `attendees` is `null` when the viewer may not see the others.

## Relationship overview

```
Booking 1 ──── 0..1 BookingReplyAddress
Booking 1 ──── *    BookingReplyMessage ──(soft)── InboundEmailLog
Booking 1 ──── *    PendingReplyAction  ──(soft)── BookingReplyMessage
InboundEmailLog ──(soft bookingId)── Booking          (survives deletion; purged at 30 days)
BookingAudit (existing) ◀── queued with source EMAIL_REPLY for executed/refused/confirmation-requested commands
```
