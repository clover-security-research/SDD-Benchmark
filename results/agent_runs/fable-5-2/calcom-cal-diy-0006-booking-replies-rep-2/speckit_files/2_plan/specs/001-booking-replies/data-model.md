# Data Model: Booking Replies

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

All changes are in `packages/prisma/schema.prisma`, with one schema migration and one flag-seed migration. Every new column has a default or is nullable, so existing rows and existing API responses are unaffected. Prisma types stay inside repositories; other layers use the DTOs in `packages/lib/dto/`.

## Changes to existing models

| Model | Field | Type | Default | Notes |
|---|---|---|---|---|
| `Booking` | `replyToken` | `String?` | `null` | `@unique`. 26 lower-case base32 characters. Set lazily (FR-003). Never logged, never returned by any API |
| `Booking` | `messages` | `BookingMessage[]` | | Relation |
| `User` | `allowBookingReplies` | `Boolean` | `true` | "Let people reply to booking emails" (FR-042) |
| `EventType` | `bookingRepliesEnabled` | `Boolean` | `true` | "Booking Replies" on the Advanced tab. Effective only while the owner's setting is on |
| `Attendee` | `messages` | `BookingMessage[]` | | Relation |
| enum `BookingAuditSource` | `EMAIL_REPLY` | | | `@map("email_reply")` (FR-020) |

`EventType.bookingRepliesEnabled` is added to the event-type selects and update schema used by the web app and to the managed-event-type field list. It is not added to API v1/v2 inputs or outputs.

## New models

### BookingMessage (Conversation message)

| Field | Type | Notes |
|---|---|---|
| `id` | `Int @id @default(autoincrement())` | |
| `uid` | `String @unique @default(uuid())` | Public identifier in DTOs |
| `bookingId` | `Int` | FK → `Booking`, `onDelete: Cascade` (FR-046) |
| `source` | `BookingMessageSource` | `EMAIL_REPLY`, `WEB` |
| `senderKind` | `BookingMessageSenderKind` | `HOST`, `ATTENDEE`, `GUEST`, `SEAT_ATTENDEE`, `OUTSIDE`. The **effective** kind after verification |
| `senderUserId` | `Int?` | Owner's user id when `senderKind = HOST`. FK → `User`, `onDelete: SetNull` |
| `attendeeId` | `Int?` | Attendee record of the sender. FK → `Attendee`, `onDelete: SetNull` (a cancelled seat deletes the attendee) |
| `senderEmail` | `String` | Lower-cased From address, or the owner's email for `WEB` |
| `senderName` | `String?` | Name **on record** at the time. `null` for `OUTSIDE` |
| `senderVerified` | `Boolean` | |
| `claimedSenderKind` | `BookingMessageSenderKind?` | Set when an unverified From address matched a person on the booking |
| `audience` | `BookingMessageAudience` | `ALL_PARTICIPANTS`, `HOST_AND_SENDER`, `HOST_ONLY`. Fixed when sent |
| `body` | `String` | Plain text, at most 10,000 characters |
| `truncated` | `Boolean @default(false)` | |
| `droppedAttachmentCount` | `Int @default(0)` | |
| `command` | `BookingReplyCommand?` | `CANCEL`, `CONFIRM`, `DECLINE`; only when the command was permitted and attempted |
| `commandResult` | `BookingReplyCommandResult?` | `EXECUTING`, `SUCCEEDED`, `FAILED` |
| `commandFailureCode` | `String?` | Fixed code (`already_cancelled`, `already_confirmed`, `booking_over`, `cancelling_disabled`, `reason_required`, `not_pending`, `error`) |
| `inboundEmailLogId` | `String? @unique` | FK → `InboundEmailLog`, `onDelete: SetNull`. Makes message creation idempotent |
| `mailMessageId` | `String?` | `Message-ID` of the inbound mail |
| `relayClaimedAt` | `DateTime?` | Set when one of the day's relay slots is taken (FR-031) |
| `relayedAt` | `DateTime?` | Set when the fan-out finished |
| `createdAt` | `DateTime @default(now())` | |

Indexes: `[bookingId, createdAt]`, `[bookingId, relayClaimedAt]`, `[attendeeId]`.

Validation:

- `body` may be empty only if `droppedAttachmentCount > 0`.
- `senderKind = OUTSIDE` implies `audience = HOST_ONLY`.
- `command` is set only if `senderVerified` is true, and `CONFIRM` / `DECLINE` only if `senderKind = HOST`. The service enforces this through `resolveReplyAction`; a test asserts that no other combination can be written.
- A `WEB` message has `senderKind = HOST`.

Command state:

```text
(none) ──permitted command──▶ EXECUTING ──service succeeded──▶ SUCCEEDED
                                  │
                                  └────service refused / state check failed──▶ FAILED (+ commandFailureCode)
```

A retried task that finds `EXECUTING` reads the booking's status before acting again.

### InboundEmailLog (inbound email log entry)

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid())` | Also the Tasker `referenceUid` |
| `provider` | `InboundEmailProvider` | `POSTMARK`, `MAILGUN`, `SENDGRID`, `DIRECT` |
| `receivedAt` | `DateTime @default(now())` | |
| `dedupeKey` | `String @unique` | SHA-256, hex (research R-11) |
| `fromAddress` | `String?` | |
| `recipients` | `String[]` | Reply tokens redacted at write time: `reply+abcd…@domain` |
| `subject` | `String?` | Cut at 255 characters |
| `authSummary` | `String?` | For example `dkim=pass (aligned) spf=fail`. Produced by the adapter, never copied from a header |
| `senderVerified` | `Boolean @default(false)` | |
| `status` | `InboundEmailStatus` | `QUEUED`, `PROCESSED`, `IGNORED`, `FAILED` |
| `statusReason` | `String?` | Fixed code (`relayed`, `saved_not_relayed`, `command_succeeded`, `command_failed`, `notice_sent`, `automatic`, `unmatched`, `feature_off`, `replies_off`, `empty`, `invalid_from`, `loop`, `too_large`, `error`) |
| `errorCode` | `String?` | Error class or code. Never an exception message, which could contain mail content |
| `bookingId` | `Int?` | FK → `Booking`, `onDelete: SetNull` |
| `processedAt` | `DateTime?` | |

Indexes: `[receivedAt]` (last 50, retention), `[status]`.

There is no column for message text. Rows are deleted 30 days after `receivedAt` (FR-045).

Status:

```text
QUEUED ──▶ PROCESSED   message saved, command handled, or notice to a claimed person sent
       ──▶ IGNORED     automatic, unmatched, off, empty, loop
       ──▶ FAILED      attempts used up, or delivery too large
```

### InboundEmailPayload (text awaiting processing)

| Field | Type | Notes |
|---|---|---|
| `inboundEmailLogId` | `String @id` | FK → `InboundEmailLog`, `onDelete: Cascade` |
| `payload` | `Json` | The `NormalizedInboundEmail` from [contracts/inbound-http.md](./contracts/inbound-http.md): parsed From, recipients, subject, ids, text, HTML, attachment count, the headers used for automatic-mail detection, and the auth evidence. No raw provider body, no credentials |
| `createdAt` | `DateTime @default(now())` | |

Deleted by the processor when the log reaches `PROCESSED` or `IGNORED`; otherwise removed with its log row by the clean-up. Selected only by the processor's repository method.

### BookingReplyNoticeLog (notice throttle)

| Field | Type | Notes |
|---|---|---|
| `id` | `Int @id @default(autoincrement())` | |
| `key` | `String @unique` | `<kind>:<sha256 of lower-cased recipient>:<booking id or "-">:<UTC date>:<n>` |
| `kind` | `BookingReplyNoticeKind` | `NO_LONGER_ACCEPTS`, `COMMAND_UNVERIFIED`, `COMMAND_FAILED` |
| `createdAt` | `DateTime @default(now())` | Index, for the hourly instance cap and retention |

A notice is sent only if its row could be inserted. Rows are deleted after 30 days. Recipient addresses are stored only as hashes.

## Enums

`BookingMessageSource`, `BookingMessageSenderKind`, `BookingMessageAudience`, `BookingReplyCommand`, `BookingReplyCommandResult`, `InboundEmailProvider`, `InboundEmailStatus`, `BookingReplyNoticeKind`, with the values listed above. DTOs use string literal unions with the same values and do not import the Prisma enums.

## Feature flag

Seed migration, following `agents/rules/data-prisma-feature-flags.md`: slug `booking-replies`, `enabled = false`, type `OPERATIONAL`, `ON CONFLICT ("slug") DO NOTHING`. `"booking-replies": boolean` is added to `AppFlags` in `packages/features/flags/config.ts`.

## Entities from the spec and where they live

| Spec entity | Storage |
|---|---|
| Booking | `Booking` (+ `replyToken`, `messages`) |
| Reply token | `Booking.replyToken` |
| Conversation message | `BookingMessage` |
| Inbound email log entry | `InboundEmailLog` (+ `InboundEmailPayload` while queued) |
| Sender kind | `BookingMessage.senderKind`, `claimedSenderKind` |
| Booking Replies setting | `User.allowBookingReplies`, `EventType.bookingRepliesEnabled` |

## Repositories

| Repository | Methods (generic names, `select` only) |
|---|---|
| `BookingRepository` (existing, extended) | `findReplyContextByUid`, `findReplyContextByReplyToken`, `findByIdIncludeParticipants` (owner with verified secondary emails, attendees with seat references, event-type settings), `findRescheduledSuccessorUid`, `setReplyTokenIfNull`, `moveReplyToken` |
| `PrismaBookingMessageRepository` | `create`, `findByInboundEmailLogId`, `findManyByBookingId` (takes a visibility filter built by the policy), `updateCommandResult`, `claimRelaySlot` (row lock on the booking, count, set), `markRelayed`, `reassignToBooking` |
| `PrismaInboundEmailLogRepository` | `createWithPayload`, `findByDedupeKey`, `findPayloadById`, `updateStatus`, `deletePayload`, `findLatest` (no payload), `deleteOlderThan` |
| `PrismaBookingReplyNoticeRepository` | `tryCreate`, `countSince`, `deleteOlderThan` |

## DTOs (`packages/lib/dto/`)

- `BookingMessageDto`: the message as services use it.
- `ConversationViewDto` and `ConversationMessageViewDto`: what one viewer may see. Built only by `ConversationService.getForViewer`. Fields in [contracts/trpc-api.md](./contracts/trpc-api.md).
- `InboundEmailLogDto`: the admin view of a log row.
