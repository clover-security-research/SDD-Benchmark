# Data Model: Booking Replies

**Feature**: `001-booking-replies` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables live in `packages/prisma/schema.prisma`. Migrations go in `packages/prisma/migrations/<timestamp>_<name>/`. Only repositories in `packages/features/booking-replies/repositories/` touch these models (CLAUDE.md data-layer rules). Services work with the DTOs in `packages/lib/dto/bookingReplies/` (string-literal unions, not Prisma enums).

## Entity overview

```text
Booking 1 ──── 0..1 BookingReplyThread                  (token, daily relay counter)
Booking 1 ──── 0..* BookingReplyMessage                 (the Conversation)
BookingReplyMessage 1 ──── 0..* BookingReplyDelivery    (one per relay recipient)
BookingReplyInboundEmail 1 ──── 0..1 BookingReplyPendingPayload   (body while queued)
BookingReplyInboundEmail 1 ──── 0..1 BookingReplyMessage          (message created from it)
BookingReplySenderNotice                                (per-address daily notice throttle)
User.bookingRepliesEnabled, EventType.bookingRepliesEnabled         (settings)
BookingAuditSource += EMAIL_REPLY                                   (audit)
Feature row "booking-replies"                                       (flag)
```

---

## 1. `BookingReplyThread` (spec: Booking reply token)

| Field | Type | Rules |
|---|---|---|
| `id` | `Int @id @default(autoincrement())` | |
| `bookingId` | `Int @unique` | FK → `Booking.id`, `onDelete: Cascade` |
| `token` | `String @unique @db.VarChar(16)` | `^[a-z2-7]{16}$`, 80 random bits (FR-003). It never changes and is never reassigned |
| `relayDay` | `DateTime? @db.Date` | UTC day of `relayCount` |
| `relayCount` | `Int @default(0)` | Messages relayed on `relayDay`. ≤ 50 (FR-026) |
| `createdAt` | `DateTime @default(now())` | |

- Created lazily on the first booking email while Booking Replies is active (R2). All seats share it (FR-002).
- Relay slots are reserved atomically (R10).
- Deleting the booking deletes the thread. Later replies to the token then count as an unknown token (FR-033).

## 2. `BookingReplyMessage` (spec: Booking reply message)

| Field | Type | Rules |
|---|---|---|
| `id` | `String @id @default(uuid(7)) @db.Uuid` | |
| `bookingId` | `Int` | FK → `Booking.id`, `onDelete: Cascade` ("deleted with their booking") |
| `inboundEmailId` | `String? @unique @db.Uuid` | FK → `BookingReplyInboundEmail.id`, `onDelete: SetNull`. Null for web-app messages. Unique ⇒ created at most once per inbound email (FR-027/032) |
| `source` | `BookingReplyMessageSource` | `EMAIL` \| `WEB_APP` |
| `matchMethod` | `BookingReplyMatchMethod` | `TOKEN` \| `BOOKING_NUMBER` \| `IN_REPLY_TO` \| `WEB_APP` (FR-005) |
| `senderKind` | `BookingReplySenderKind` | `HOST` \| `TEAM_MEMBER` \| `ATTENDEE` \| `GUEST` \| `SEAT_ATTENDEE` \| `OUTSIDE` (FR-007, R7). It is forced to `OUTSIDE` when `matchMethod ≠ TOKEN/WEB_APP` (FR-006) |
| `senderEmail` | `String` | Normalised (trimmed, lower-case) |
| `senderName` | `String @db.VarChar(64)` | Cleaned (R16) |
| `senderUserId` | `Int?` | Set for `HOST`/`TEAM_MEMBER`. Soft reference (no FK), so history survives user deletion |
| `senderAttendeeId` | `Int?` | Soft reference to `Attendee.id`. Attendee rows are deleted on seat cancel |
| `seatReferenceUid` | `String?` | The sender's seat, or the target seat group for `SEAT_GROUP` audience |
| `senderAuthVerdict` | `BookingReplySenderAuth` | `PASS` \| `FAIL` \| `NONE` \| `NOT_APPLICABLE` (web app). Non-`PASS` email ⇒ shown "not verified" (FR-020) |
| `audience` | `BookingReplyAudience` | `EVERYONE` \| `SESSION` \| `SEAT_GROUP` \| `HOST_ONLY` (R15). Set at save time and never recomputed |
| `body` | `String @db.Text` | Plain text, ≤ 10,000 chars plus the system-added truncation and attachment notes (FR-028/029) |
| `attachmentCount` | `Int @default(0)` | Count only. Attachments are never stored |
| `truncated` | `Boolean @default(false)` | |
| `command` | `BookingReplyCommand?` | `CANCEL` \| `CONFIRM` \| `DECLINE`. Null ⇒ plain message (FR-010) |
| `commandReason` | `String? @db.VarChar(500)` | Rest of the first line, for CANCEL/DECLINE |
| `commandStatus` | `BookingReplyCommandStatus?` | `PENDING` \| `DONE` \| `AWAITING_LINK` \| `REFUSED` (FR-012/015) |
| `commandRefusalReason` | `String?` | One of the codes in [contracts/notices.md](./contracts/notices.md) |
| `relayStatus` | `BookingReplyRelayStatus` | `PENDING` \| `RELAYED` \| `CAPPED` \| `NOT_RELAYED` (command-only / nothing to relay) |
| `providerMessageId` | `String?` | From the provider / `Message-ID` |
| `createdAt` | `DateTime @default(now())` | Conversation order |

Indexes: `@@index([bookingId, createdAt])`.

**Validation rules**
- `body.length > 0`. Empty replies are never saved (edge case).
- `senderKind = OUTSIDE ⇒ audience = HOST_ONLY ∧ command handling = message only` (FR-011, D2, D9).
- `command ≠ null ⇒ commandStatus ≠ null`.
- `source = WEB_APP ⇒ senderKind = HOST ∧ senderAuthVerdict = NOT_APPLICABLE ∧ command = null`. The panel sends messages only.

**Command state transitions** (`commandStatus`):

```text
            ┌─────────────── permission denied / pre-check failed ──────────────► REFUSED  (notice to recognised sender)
            │
(null)──► PENDING ──┬── senderAuth = PASS ── handler succeeds ──────────────────► DONE     ("Cancelled by reply from …")
                    │                     └─ handler throws ─────────────────────► REFUSED  (reason cancel_failed/confirm_failed)
                    └── senderAuth ≠ PASS ── link email sent to address on file ─► AWAITING_LINK
```
`PENDING` is only an in-flight state. A retry that finds `PENDING` re-checks the booking state before it re-runs anything (R10).

**Relay state transitions** (`relayStatus`): `PENDING → RELAYED` (a slot was reserved and deliveries were created) or `PENDING → CAPPED` (no slot). Messages that are a permitted command which ran or awaits a link go `PENDING → NOT_RELAYED`. The Conversation shows the system line, and the normal cancellation/confirmation emails reach participants. A refused command is relayed like a message (FR-011).

## 3. `BookingReplyDelivery`

| Field | Type | Rules |
|---|---|---|
| `id` | `String @id @default(uuid(7)) @db.Uuid` | |
| `messageId` | `String @db.Uuid` | FK → `BookingReplyMessage.id`, `onDelete: Cascade` |
| `recipientEmail` | `String` | Normalised |
| `recipientKind` | `BookingReplySenderKind` | |
| `sentAt` | `DateTime?` | Null until the transport accepts the email |
| `error` | `String?` | Last transport error code (never a body) |

`@@unique([messageId, recipientEmail])`. A retry sends only the rows where `sentAt IS NULL` (FR-032).

## 4. `BookingReplyInboundEmail` (spec: Inbound email log entry)

| Field | Type | Rules |
|---|---|---|
| `id` | `String @id @default(uuid(7)) @db.Uuid` | |
| `provider` | `BookingReplyProvider` | `POSTMARK` \| `MAILGUN` \| `SENDGRID` \| `MTA` |
| `receivedAt` | `DateTime @default(now())` | |
| `dedupeKey` | `String @unique` | `provider:messageId` or a raw hash (FR-027) |
| `providerReplayKey` | `String? @unique` | Mailgun `token` (replay protection, R4) |
| `fromEmail` | `String` | |
| `toEmails` | `String[]` | To + Cc as received (token addresses included, needed for troubleshooting) |
| `subject` | `String @db.VarChar(998)` | |
| `senderAuthVerdict` | `BookingReplySenderAuth` | |
| `senderAuthDetail` | `String? @db.VarChar(500)` | e.g. `dmarc=pass` / `spf=pass smtp.mailfrom=…` |
| `status` | `BookingReplyInboundStatus` | `QUEUED` \| `PROCESSED` \| `IGNORED` \| `FAILED` |
| `statusReason` | `String?` | e.g. `automatic`, `empty`, `unmatched`, `unknown_token`, `disabled`, `duplicate_token`, `booking_deleted`, `cancel_failed` |
| `matchMethod` | `BookingReplyMatchMethod?` | |
| `bookingId` | `Int?` | Soft reference (the log outlives bookings for 30 days) |
| `error` | `String?` | Error code/message without body content (FR-044) |
| `processedAt` | `DateTime?` | |

Indexes: `@@index([receivedAt])` (admin list + cleanup) and `@@index([fromEmail, receivedAt])`.
**Never stores the body** (FR-035). Rows older than 30 days are deleted by cron (FR-042).

**Status transitions**: `QUEUED → PROCESSED | IGNORED | FAILED`. `FAILED` happens only after the final attempt (FR-032). The endpoint inserts `QUEUED`. An endpoint-detected automatic email is inserted directly as `IGNORED/automatic` with no pending payload and no task.

## 5. `BookingReplyPendingPayload`

| Field | Type | Rules |
|---|---|---|
| `inboundEmailId` | `String @id @db.Uuid` | FK → `BookingReplyInboundEmail.id`, `onDelete: Cascade` |
| `payload` | `Json` | The normalised `InboundEmail` DTO ([contracts/inbound-email.md](./contracts/inbound-email.md)). The text is already extracted and ≤ 10,000 chars |
| `createdAt` | `DateTime @default(now())` | |

It is deleted as soon as processing reaches a terminal state, so the body is kept only while the email is queued.

## 6. `BookingReplySenderNotice`

| Field | Type | Rules |
|---|---|---|
| `senderEmail` | `String` | Normalised |
| `day` | `DateTime @db.Date` | UTC |
| `createdAt` | `DateTime @default(now())` | |

`@@id([senderEmail, day])`. It is used for the FR-033 "no longer accepts replies" throttle (at most one per address per day). Rows are deleted after 2 days.

## 7. Settings columns

| Model | Field | Default | Notes |
|---|---|---|---|
| `User` | `bookingRepliesEnabled Boolean @default(true)` | on | "Let people reply to booking emails" (Settings → General) |
| `EventType` | `bookingRepliesEnabled Boolean @default(true)` | on | Advanced tab. Added to `allManagedEventTypeProps` |

**Effective state** (R14): `flag("booking-replies") ∧ BOOKING_REPLIES_INBOUND_DOMAIN ∧ providers.length > 0 ∧ user.bookingRepliesEnabled ∧ (eventType?.bookingRepliesEnabled ?? true)`.

## 8. Changes to existing enums and records

- `enum BookingAuditSource` gains `EMAIL_REPLY @map("email_reply")`. `ActionSourceSchema` / `ValidActionSourceSchema` in `packages/features/booking-audit/lib/types/actionSource.ts` are updated to match.
- `Feature` seed: `('booking-replies', false, 'OPERATIONAL', 'Booking Replies: reply-to-booking inbound email')`.
- `CalendarEvent` (TS only, `packages/types/Calendar.d.ts`) gains `bookingReply?: BookingReplyContext | null`.

## 9. New Prisma enums

`BookingReplyMessageSource`, `BookingReplyMatchMethod`, `BookingReplySenderKind`, `BookingReplySenderAuth`, `BookingReplyAudience`, `BookingReplyCommand`, `BookingReplyCommandStatus`, `BookingReplyRelayStatus`, `BookingReplyProvider`, `BookingReplyInboundStatus`. Each value uses `@map("snake_case")`, as `BookingAuditSource` does.

## 10. Migrations (in PR order)

1. `<ts>_add_booking_replies_tables`: the threads, messages, deliveries, inbound emails, pending payloads and sender notices, plus the enums.
2. `<ts>_add_booking_replies_settings`: the `User` and `EventType` columns.
3. `<ts>_add_email_reply_booking_audit_source`: the enum value.
4. `<ts>_seed_booking_replies_feature`: the `Feature` row.

## DTOs (`packages/lib/dto/bookingReplies/`)

- `BookingReplyMessageDto`: id, createdAt, source, senderKind, senderName, `senderEmail | null` (null when the viewer may not see it, R15), `senderVerified: boolean`, body, attachmentCount, truncated, command, commandStatus, `commandRefusalReason`, relayStatus. It never contains the token, `inboundEmailId` or provider ids.
- `BookingReplyInboundEmailLogDto`: the admin-list projection of `BookingReplyInboundEmail` (no body by construction).
- `BookingReplyStatusDto`: `{ instanceEnabled, flagEnabled, inboundDomain, providers: { id, configured, routeUrl }[] }`. It never contains secrets.
