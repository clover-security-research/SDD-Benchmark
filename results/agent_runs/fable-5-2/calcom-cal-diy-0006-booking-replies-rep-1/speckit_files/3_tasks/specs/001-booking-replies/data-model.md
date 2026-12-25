# Data Model: Booking Replies

**Feature**: `001-booking-replies` | **Date**: 2026-12-24

All models go in `packages/prisma/schema.prisma`, each group with its own migration under `packages/prisma/migrations/`. Decision numbers (D…) refer to [research.md](./research.md).

## New enums

| Enum | Values |
|---|---|
| `InboundEmailProvider` | `POSTMARK`, `MAILGUN`, `SENDGRID`, `SMTP` |
| `InboundEmailStatus` | `QUEUED`, `PROCESSED`, `IGNORED`, `FAILED` |
| `InboundEmailMatch` | `REPLY_ADDRESS`, `BOOKING_NUMBER`, `ANSWERED_EMAIL`, `NONE` |
| `BookingMessageSource` | `EMAIL`, `APP` |
| `BookingMessageSenderRole` | `HOST`, `ATTENDEE`, `GUEST`, `OUTSIDE` |
| `BookingMessageKind` | `MESSAGE`, `COMMAND` |
| `BookingReplyCommand` | `CANCEL`, `CONFIRM`, `DECLINE` |
| `BookingReplyCommandOutcome` | `CARRIED_OUT`, `NOT_ALLOWED`, `SENDER_NOT_VERIFIED`, `ALREADY_CANCELLED`, `ALREADY_CONFIRMED`, `NOT_AWAITING_CONFIRMATION`, `BOOKING_ENDED`, `EVENT_TYPE_RULE`, `FAILED` |
| `BookingMessageRelayStatus` | `NOT_APPLICABLE`, `RELAYED`, `LIMIT_REACHED` |
| `BookingMessageRecipientStatus` | `PENDING`, `SENT`, `FAILED`, `VISIBLE_ONLY` |

Existing enum changed: `BookingAuditSource` gains `EMAIL_REPLY @map("email_reply")` (D11).

## `BookingReplyAddress` (new)

The booking's reply address (spec entity "Booking reply address").

| Field | Type | Notes |
|---|---|---|
| `id` | `Int @id @default(autoincrement())` | |
| `bookingId` | `Int @unique` | FK to `Booking`, `onDelete: Cascade`. One per booking; a seated slot is one booking. |
| `token` | `String @unique` | 26 characters `a-z2-7` (D3). |
| `createdAt` | `DateTime @default(now())` | |

Rules: created on first use, never changed, never reused. Lookup by token is exact after lower-casing.

## `BookingMessage` (new)

One entry in a Conversation (spec entities "Conversation" and "Message"). The Conversation of a booking is its `BookingMessage` rows ordered by `createdAt`, then `id`.

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid())` | |
| `bookingId` | `Int` | FK to `Booking`, `onDelete: Cascade`. |
| `source` | `BookingMessageSource` | `EMAIL` for replies, `APP` for the host panel. |
| `inboundEmailId` | `String? @unique` | Id of the `InboundEmail` it came from. Plain value, no FK, so it outlives the 30-day log and keeps one message per inbound email. |
| `kind` | `BookingMessageKind` | |
| `senderRole` | `BookingMessageSenderRole` | |
| `senderEmail` | `String` | Address on record; for `OUTSIDE`, the From address. Stored lower-case. |
| `senderName` | `String?` | Name on record at the time. `null` for `OUTSIDE`. |
| `senderUserId` | `Int?` | Set for `HOST`. No FK. |
| `senderAttendeeId` | `Int?` | Set for `ATTENDEE` and `GUEST`. No FK; attendee rows are deleted when a seat is cancelled. |
| `senderVerified` | `Boolean` | Result of the sender check; `true` for `APP`. |
| `text` | `String` | Plain text, at most 10,000 characters. For a carried-out command, the first line (keyword and reason). |
| `truncated` | `Boolean @default(false)` | |
| `attachmentsDropped` | `Int @default(0)` | |
| `command` | `BookingReplyCommand?` | Set when `kind = COMMAND`. |
| `commandOutcome` | `BookingReplyCommandOutcome?` | Set when `kind = COMMAND`. |
| `relayStatus` | `BookingMessageRelayStatus` | |
| `createdAt` | `DateTime @default(now())` | Arrival order. |

Indexes: `@@index([bookingId, createdAt])`.

Rules:

- `kind = COMMAND` entries are written for every reply whose first word is a keyword and whose sender is allowed that keyword (or is a recognised person who failed the sender check). They are not relayed (`relayStatus = NOT_APPLICABLE`).
- A keyword from a sender who may not use it (FR-016), and a near miss of a keyword, are stored as `kind = MESSAGE` and relayed under the rules for that sender.
- `text` never holds HTML. It is never interpreted when shown (D19).

## `BookingMessageRecipient` (new)

Who an entry was relayed to and who may see it on the booking page (spec: "who it was relayed to").

| Field | Type | Notes |
|---|---|---|
| `id` | `Int @id @default(autoincrement())` | |
| `messageId` | `String` | FK to `BookingMessage`, `onDelete: Cascade`. |
| `role` | `BookingMessageSenderRole` | `HOST`, `ATTENDEE` or `GUEST`. |
| `userId` | `Int?` | For the host. No FK. |
| `attendeeId` | `Int?` | For attendees. No FK. |
| `email` | `String` | Address the relay was sent to, lower-case. |
| `status` | `BookingMessageRecipientStatus` | `VISIBLE_ONLY`: may see the entry, no email sent (command outcomes; messages over the daily limit). |
| `sentAt` | `DateTime?` | |

Constraints: `@@unique([messageId, email])`, `@@index([attendeeId])`.

Rows are produced only by `computeRelayPlan` (D12). For a `COMMAND` entry with outcome `CARRIED_OUT` the rows are `VISIBLE_ONLY` for: everyone on the booking when the whole booking changed state; the host only when one seat was cancelled. For other command outcomes there are no rows (host panel only).

## `InboundEmail` (new)

The troubleshooting log entry (spec entity "Inbound log entry"). Holds no message text.

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid())` | |
| `provider` | `InboundEmailProvider` | |
| `receivedAt` | `DateTime @default(now())` | |
| `dedupeKey` | `String @unique` | D7. |
| `fromAddress` | `String?` | Single From address, lower-case; `null` when From is missing or has several addresses. |
| `recipients` | `String[]` | All recipient addresses, lower-case. |
| `subject` | `String?` | Cut at 255 characters. |
| `authResults` | `Json` | `{ verifiedFromDomain: boolean, spf?: string, dkim?: { domain: string, result: string }[], dmarc?: string, basis?: string }`. |
| `status` | `InboundEmailStatus @default(QUEUED)` | |
| `statusReason` | `String?` | Code: `AUTO_REPLY`, `BOUNCE`, `LOOP`, `EMPTY`, `UNMATCHED`, `REPLIES_OFF`, `MESSAGE`, `COMMAND`, … |
| `matchedBy` | `InboundEmailMatch?` | |
| `bookingId` | `Int?` | No FK. |
| `error` | `String?` | Error class and code, no text of the email. |
| `attempts` | `Int @default(0)` | |
| `lockedAt` | `DateTime?` | Processing claim; stale after 5 minutes. |
| `commandStartedAt` | `DateTime?` | At-most-once guard (D7). |
| `noticeSentAt` | `DateTime?` | Counted for the 5-per-day limit. |
| `noticeKind` | `String?` | `COMMAND_FAILED`, `KEYWORD_TYPO`, `CLOSED`. |
| `processedAt` | `DateTime?` | |

Indexes: `@@index([receivedAt])`, `@@index([fromAddress, noticeSentAt])`, `@@index([status, receivedAt])`.

Retention: rows older than 30 days are deleted daily (FR-041).

State transitions:

```text
QUEUED ──processed──────────────► PROCESSED   (message saved and relayed, or command handled)
QUEUED ──auto-reply / empty / no booking / replies off──► IGNORED
QUEUED ──error, attempts ≤ 3────► QUEUED      (new task after 1, 5, 15 minutes)
QUEUED ──error, attempts > 3────► FAILED
```

## `InboundEmailPayload` (new)

The content waiting to be processed (spec entity "Inbound email"). Kept apart from the log so the log never holds text.

| Field | Type | Notes |
|---|---|---|
| `inboundEmailId` | `String @id` | FK to `InboundEmail`, `onDelete: Cascade`. |
| `data` | `Json` | Normalised email: `from`, `to[]`, `cc[]`, `bcc[]`, `envelopeFrom`, `envelopeTo[]`, `subject`, `messageId`, `inReplyTo`, `references[]`, `text`, `html`, `attachmentCount`, and the headers named in D16. `text` and `html` are each cut at 200,000 characters at intake. |
| `createdAt` | `DateTime @default(now())` | |

Deleted in the same transaction that sets a final status on the `InboundEmail`. The daily clean-up also deletes any payload older than 7 days.

## Changed models

| Model | Change | Notes |
|---|---|---|
| `User` | `allowBookingReplies Boolean @default(true)` | Host setting **Let people reply to booking emails** (FR-033). |
| `EventType` | `bookingRepliesEnabled Boolean @default(true)` | Event type setting **Booking Replies**. Added to `allManagedEventTypeProps` and `allManagedEventTypePropsForZod` in `packages/prisma/zod-utils.ts`, to `buildEventType` in `packages/lib/test/builder.ts`, and to the event type selects that feed the edit form. |
| `Booking` | relations `replyAddress BookingReplyAddress?`, `messages BookingMessage[]` | No new columns. |
| `Feature` (data) | row `booking-replies`, `enabled = false` | Seed migration; `"booking-replies": boolean` added to `AppFlags`. |

Booking history (spec entity "Booking history entry"): no table change. `BookingAudit.source` can be `EMAIL_REPLY`, and `BookingAudit.context` can carry `emailReplyFrom` (D11).

## Derived values (not stored)

| Value | How |
|---|---|
| Reply address | `<BOOKING_REPLY_LOCAL_PART>+<token>@<BOOKING_REPLY_DOMAIN>` |
| Booking number in subjects | `Booking.id`, as ` [#<id>]` |
| Whether Booking Replies applies to a booking | domain set, flag on, `User.allowBookingReplies`, `EventType.bookingRepliesEnabled` (D18) |
| Relays today for a booking | `BookingMessage` rows with `relayStatus = RELAYED` and `createdAt` in the last 24 hours |
| Notices today for an address | `InboundEmail` rows with that `fromAddress` and `noticeSentAt` in the last 24 hours |

## Validation rules from the requirements

| Rule | Source |
|---|---|
| Message text 1 to 10,000 characters after trimming; longer input is cut and flagged | FR-010 |
| Host panel input: same limit, rejected instead of cut when longer | FR-027 |
| One `BookingMessage` per `inboundEmailId` | FR-032 |
| One `InboundEmail` per `dedupeKey` | FR-032 |
| At most 50 relayed messages per booking per 24 hours | FR-028 |
| At most 5 notices per address per 24 hours | FR-031 |
| Credential values at least 32 characters, otherwise the path counts as not configured | FR-036 |
