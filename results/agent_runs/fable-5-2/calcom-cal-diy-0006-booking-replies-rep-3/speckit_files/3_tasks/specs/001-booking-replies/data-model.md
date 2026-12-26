# Data Model: Booking Replies

**Date**: 2026-12-25 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All models are added to `packages/prisma/schema.prisma` in one migration. Only `Prisma*Repository` classes in `packages/features/booking-replies/repositories` touch them. Field names below are the planned Prisma names; types are Prisma types.

## Overview

```text
User 1───* Booking 1───0..1 BookingConversation 1───* BookingMessage 1───* BookingMessageDelivery
                │                                            │
                └──────────0..* InboundEmail 0..1────────────┘
                                 (log, 30 days)

BookingReplyNotice   (notice limits, 30 days, no relations)
User.bookingRepliesEnabled, EventType.bookingRepliesEnabled, Feature "booking-replies"
```

## BookingConversation

The booking's reply address and the anchor for its messages. Spec entities: *Booking reply address*, *Conversation*.

| Field | Type | Notes |
|-------|------|-------|
| `id` | `String @id @default(uuid())` | Not secret. Appears in outgoing Message-IDs |
| `bookingId` | `Int @unique` | FK → `Booking.id`, `onDelete: Cascade`. Re-pointed when the booking is rescheduled |
| `replyToken` | `String @unique` | 20 lower-case base32 characters from `crypto.randomBytes`. Secret |
| `createdAt` | `DateTime @default(now())` | |

Rules:

- Exactly one per booking, created the first time a booking email is sent while Booking Replies is enabled for that booking (FR-002, FR-003). Creation is an upsert on `bookingId`, so two emails sent at once get the same row.
- Reschedule (FR-005): if the booking has `rescheduled = true` and a newer booking has `fromReschedule = <this uid>`, `bookingId` is moved to the newest booking in the chain. If the newer booking already has a conversation (possible only when emails for it were sent before the move), its messages are moved to the older conversation and the newer row is deleted, so the older token keeps working.
- Never returned to clients. The reply address is not shown in the app.

## BookingMessage

One entry in a Conversation: a message, or the record of a command. Spec entities: *Message*, *Booking history entry*.

| Field | Type | Notes |
|-------|------|-------|
| `id` | `String @id @default(uuid())` | |
| `conversationId` | `String` | FK → `BookingConversation.id`, `onDelete: Cascade` |
| `kind` | `BookingMessageKind` | `MESSAGE`, `COMMAND` |
| `source` | `BookingMessageSource` | `EMAIL_REPLY`, `WEB` |
| `senderRole` | `BookingMessageSenderRole` | `HOST`, `ATTENDEE`, `GUEST`, `OUTSIDE` |
| `senderVerified` | `Boolean` | False for every `OUTSIDE` sender and for recognised senders that failed verification |
| `senderRecognisedAs` | `BookingMessageSenderRole?` | Set when an unverified From line named a person on the booking; drives the "unverified" label |
| `senderEmail` | `String` | Lower-cased From address (for `WEB`: the owner's email) |
| `senderName` | `String?` | Name **from the booking record** at the time. Null for outside and unverified senders (FR-026) |
| `senderUserId` | `Int?` | Owner's user id for host messages. No FK |
| `senderAttendeeId` | `Int?` | No FK: attendee rows are hard-deleted on seat cancellation |
| `audience` | `BookingMessageAudience` | `EVERYONE`, `HOST_AND_SENDER`, `HOST_ONLY`. Fixed when saved (research R-13) |
| `text` | `String @db.Text` | Plain text, at most 10,000 characters. For a command: the full extracted reply |
| `truncated` | `Boolean @default(false)` | |
| `attachmentsDropped` | `Int @default(0)` | |
| `command` | `BookingReplyCommand?` | `CANCEL`, `CONFIRM`, `DECLINE`. Null for `MESSAGE`, except typos (see below) |
| `commandResult` | `BookingReplyCommandResult?` | `EXECUTED`, `NOT_ALLOWED`, `UNVERIFIED`, `WRONG_STATE`, `RULE_REFUSED`, `TYPO`, `FAILED` |
| `commandDetail` | `String?` | Reason code, for example `already_cancelled`, `booking_ended`, `not_pending`, `cancelling_disabled`, `reason_required`, `host_only`, `guest_cannot_cancel` |
| `commandReason` | `String?` | Rest of the first line, at most 500 characters |
| `relayState` | `BookingMessageRelayState` | `PENDING`, `RELAYED`, `CAPPED`, `NOT_RELAYED` |
| `inboundEmailId` | `String? @unique` | FK → `InboundEmail.id`, `onDelete: SetNull`. Unique: one inbound email creates at most one entry |
| `createdAt` | `DateTime @default(now())` | |

Indexes: `[conversationId, createdAt]`.

Validation and rules:

- `text` is stored and shown as plain text only (FR-031).
- `kind = COMMAND` ⇔ `commandResult` is one of `EXECUTED`, `NOT_ALLOWED`, `UNVERIFIED`, `WRONG_STATE`, `RULE_REFUSED`, `FAILED`. A typo is `kind = MESSAGE` with `command` set to the keyword that was meant and `commandResult = TYPO`.
- `audience` for commands: `EXECUTED` and `WRONG_STATE` follow the sender's normal audience; `NOT_ALLOWED` follows the sender's normal audience (the reply "is kept as a message", US3.3); `UNVERIFIED` is always `HOST_ONLY`.
- `HOST_AND_SENDER`: the sender is identified for viewing by `senderEmail` matching the email of the seat attendee who opens the page.
- Deleted with the booking through the cascade (FR-039). Kept when Booking Replies is turned off (US7.4).

State of `relayState`:

```text
PENDING ──all recipients have a delivery row──▶ RELAYED
PENDING ──daily cap reached──────────────────▶ CAPPED
(created) ──nothing to relay──────────────────▶ NOT_RELAYED   (for example, UNVERIFIED command where the owner gets the notice instead)
```

## BookingMessageDelivery

One relayed email. Makes relaying safe to retry and gives the count for the daily cap.

| Field | Type | Notes |
|-------|------|-------|
| `id` | `String @id @default(uuid())` | |
| `messageId` | `String` | FK → `BookingMessage.id`, `onDelete: Cascade` |
| `recipientEmail` | `String` | Lower-cased |
| `createdAt` | `DateTime @default(now())` | |

Constraints: `@@unique([messageId, recipientEmail])`.

The daily cap (FR-033) counts `BookingMessage` rows with `relayState = RELAYED` in the conversation over the last 24 hours.

## InboundEmail

The inbound log. Spec entity: *Inbound email log entry*. Visible to instance administrators only. Deleted after 30 days.

| Field | Type | Notes |
|-------|------|-------|
| `id` | `String @id @default(uuid())` | The only thing in the task payload |
| `provider` | `InboundEmailProvider` | `POSTMARK`, `MAILGUN`, `SENDGRID`, `SMTP` |
| `dedupeKey` | `String @unique` | Research R-07 |
| `receivedAt` | `DateTime @default(now())` | |
| `fromAddress` | `String` | Lower-cased. Empty when the From line has no single address |
| `envelopeFrom` | `String?` | |
| `toAddress` | `String` | The recipient at the reply domain, with the token replaced by `…` after processing |
| `subject` | `String?` | At most 255 characters |
| `messageIdHeader` | `String?` | |
| `references` | `String[]` | `In-Reply-To` and `References`, at most 20 entries |
| `authResults` | `Json` | `{ spf, spfDomain, dkim, dkimDomains, dmarc, aligned, verified, trusted, source }` (FR-016). `trusted: false` when the adapter's gate is closed (research R-06) |
| `isAutomatic` | `Boolean @default(false)` | |
| `attachmentCount` | `Int @default(0)` | |
| `textBody` | `String? @db.Text` | Parsed plain text, capped at 100,000 characters before reply extraction. **Set to null when processing ends** |
| `status` | `InboundEmailStatus` | `QUEUED`, `PROCESSING`, `PROCESSED`, `IGNORED`, `FAILED` |
| `statusReason` | `String?` | For example `auto_reply`, `empty`, `unknown_address`, `replies_off`, `rate_limited`, `duplicate_command`, or the error class on failure. Never message text |
| `matchedBy` | `InboundEmailMatch?` | `REPLY_ADDRESS`, `BOOKING_NUMBER`, `MESSAGE_REFERENCE`, `UNMATCHED` (FR-040) |
| `bookingId` | `Int?` | FK → `Booking.id`, `onDelete: SetNull` |
| `attempts` | `Int @default(0)` | |
| `claimedAt` | `DateTime?` | A `PROCESSING` row older than 10 minutes may be claimed again |
| `commandAttemptedAt` | `DateTime?` | Checkpoint: set just before a command is run |
| `processedAt` | `DateTime?` | |

Indexes: `[receivedAt]`, `[provider, receivedAt]`, `[fromAddress, receivedAt]`, `[status, receivedAt]`.

State:

```text
            ┌─────────────── retry (attempts < 5) ───────────────┐
            ▼                                                    │
QUEUED ──claim──▶ PROCESSING ──ok──────────────▶ PROCESSED       │
   │                  │──automatic / empty / unknown / off──▶ IGNORED
   │                  └──error──────────────────────────────────┘
   │                  └──error on last attempt──▶ FAILED
   └──per-sender limit at ingest──▶ IGNORED (rate_limited)
```

Rules:

- Inserted only after the request has proved its source (FR-007). A refused request leaves no row.
- A second delivery with the same `dedupeKey` inserts nothing (FR-009).
- The reply token is masked in `toAddress` once the row has been matched, so the admin log does not hand out working reply addresses.

## BookingReplyNotice

Counts notices so the limits in FR-033 work without Redis. Deleted after 30 days.

| Field | Type | Notes |
|-------|------|-------|
| `id` | `String @id @default(uuid())` | |
| `recipientEmail` | `String` | Lower-cased |
| `bookingId` | `Int?` | No FK. Null for the Closed notice to an unknown address |
| `kind` | `BookingReplyNoticeKind` | `COMMAND_FAILED`, `ONE_CLICK`, `HOST_ONLY`, `TYPO`, `CLOSED`, `DAILY_CAP`, `OUTSIDE_COMMAND` |
| `createdAt` | `DateTime @default(now())` | |

Indexes: `[recipientEmail, createdAt]`, `[bookingId, createdAt]`.

## Changes to existing models

| Model | Change | Notes |
|-------|--------|-------|
| `User` | `bookingRepliesEnabled Boolean @default(true)` | FR-037. Added to `UserRepository` selects, `me.get`, `updateProfile` schema |
| `EventType` | `bookingRepliesEnabled Boolean?` | Null = follow the host. Added to the event type update schema, form types, `useEventTypeForm` defaults, editor select, both managed-property lists in `packages/prisma/zod-utils.ts`, `packages/lib/test/builder.ts` |
| `Booking` | relations only: `conversation BookingConversation?`, `inboundEmails InboundEmail[]` | No new column |
| `Feature` | seeded row `booking-replies`, `enabled = false`, `type = OPERATIONAL` | Migration `…_seed_booking_replies_feature`, pattern from `agents/rules/data-prisma-feature-flags.md`; added to `AppFlags` and `useFlags` |
| `Task` | no schema change; new type string `processBookingReply` | Payload `{ inboundEmailId: string }` |

## Settings that are not stored in the database

| Name | Where | Meaning |
|------|-------|---------|
| `BOOKING_REPLIES_DOMAIN` | env | Reply domain. Unset = feature off for the instance |
| `BOOKING_REPLIES_POSTMARK_SECRET`, `BOOKING_REPLIES_SENDGRID_SECRET`, `BOOKING_REPLIES_MAILGUN_SIGNING_KEY`, `BOOKING_REPLIES_SMTP_SECRET` | env | Each one enables its inbound option. Minimum 32 characters |
| `BOOKING_REPLIES_SMTP_AUTHSERV_ID` | env | Name of the operator's mail server in `Authentication-Results` |
| `BOOKING_REPLIES_MAX_INBOUND_BYTES` | env | Default 10485760 |

All are declared in `.env.example` and `turbo.json` `globalEnv`, and read through constants in `packages/lib/constants.ts`.

## DTOs (`packages/lib/dto`)

- `BookingConversationDto`: `{ canSend: boolean; repliesEnabled: boolean; participantsLine: { hostName: string; names: string[]; otherAttendeeCount: number | null }; entries: BookingConversationEntryDto[] }`
- `BookingConversationEntryDto`: `{ id; kind: "MESSAGE" | "COMMAND"; createdAt; senderLabel: string; senderRole: "HOST" | "ATTENDEE" | "GUEST" | "OUTSIDE"; isOwn: boolean; unverified: boolean; text: string | null; truncated: boolean; attachmentsDropped: number; outcome: { command; result; detail } | null }`

  `senderLabel` is already resolved for the viewer: a name from the booking, or (host view only) an email address. For a non-host viewer, `text` of a command entry is null and only the outcome is given. No DTO carries `replyToken`, `senderEmail` of another person for a non-host viewer, or `audience`.
- `InboundEmailLogDto`: the `InboundEmail` columns except `textBody` and `dedupeKey`.

Roles and statuses in DTOs are string literal unions, not Prisma enums.

## Requirement coverage

| Requirement | Where it is held |
|-------------|------------------|
| FR-002, FR-003, FR-005 | `BookingConversation` |
| FR-009 | `InboundEmail.dedupeKey`, `status`, `claimedAt`, `commandAttemptedAt`; `BookingMessage.inboundEmailId` unique; `BookingMessageDelivery` unique |
| FR-010 | `InboundEmail` indexes on `receivedAt` |
| FR-016, FR-038, FR-040 | `InboundEmail.authResults`, `status`, `matchedBy` |
| FR-022 | `BookingMessage` with `kind = COMMAND` |
| FR-023, FR-027, FR-028 | `BookingMessage.audience` plus the view service |
| FR-026 | `senderName` from the booking; null for outside and unverified |
| FR-033 | `relayState`, `BookingReplyNotice` |
| FR-037 | `User.bookingRepliesEnabled`, `EventType.bookingRepliesEnabled` |
| FR-039 | Cascades from `Booking`; 30-day cleanup of `InboundEmail` and `BookingReplyNotice`; `textBody` nulled |
