# Data Model: Booking Replies

## Booking (existing, extended)

| Field | Type | Notes |
|---|---|---|
| `replyToken` | `String? @unique` | New. 128-bit random, base32 lowercase, created lazily on first outgoing email (FR-002). Never reused or shown in the UI. |

Relations added: `messages BookingMessage[]`, `inboundEmails InboundEmail[]`.

## BookingMessage (new)

One Conversation message. On seated events it hangs off the slot's single `Booking` row, so all seats share it.

| Field | Type | Rules |
|---|---|---|
| `id` | `Int @id` | |
| `bookingId` | `Int` → Booking, cascade | index `(bookingId, createdAt)` |
| `senderRole` | enum `BookingMessageSenderRole` `HOST \| ATTENDEE \| GUEST \| OUTSIDE` | Seat attendees are `ATTENDEE`, with `seatReferenceUid`. |
| `senderEmail` | `String` | Lower-cased From address; never rendered where attendees are hidden. |
| `senderName` | `String?` | |
| `attendeeId` | `Int?` → Attendee, set null | Which attendee/seat the sender is. |
| `seatReferenceUid` | `String?` | |
| `body` | `String` | Plain text, ≤ 10,000 chars (FR-014). |
| `truncated` | `Boolean @default(false)` | |
| `droppedAttachments` | `Int @default(0)` | Drives "N attachment(s) was/were not included". |
| `command` | enum `BookingMessageCommand?` `CANCEL \| CONFIRM \| DECLINE` | Set only for executed commands. |
| `commandOutcome` | `String?` | Human-readable, e.g. "Cancelled by reply from j.kowalski@…". |
| `source` | enum `BookingMessageSource` `EMAIL \| PANEL` | |
| `inboundEmailId` | `Int? @unique` → InboundEmail, set null | |
| `relayedAt` | `DateTime?` | Null when capped or no recipients. Daily cap counts rows with `relayedAt` in the last 24 h. |
| `createdAt` | `DateTime @default(now())` | |

Validation: body trimmed, non-empty unless it is a command; a command from a sender who may not use it, or that is not verified, is **not** stored as a message (spec edge case).

## InboundEmail (new, troubleshooting log)

| Field | Type | Rules |
|---|---|---|
| `id` | `Int @id` | |
| `provider` | enum `InboundEmailProvider` `POSTMARK \| MAILGUN \| SENDGRID \| DIRECT` | Provider whose check admitted the post (not the configured one). |
| `dedupeKey` | `String @unique` | R-13. |
| `receivedAt` | `DateTime @default(now())` | index; purged after 30 days. |
| `fromAddress`, `toAddresses` (`String[]`), `subject` | | `subject` truncated to 255; **no body**. |
| `authResults` | `Json?` | `{ spf, dkim, dmarc, alignedDomain }` as reported. |
| `status` | enum `InboundEmailStatus` `QUEUED \| PROCESSED \| IGNORED \| FAILED` | |
| `matchMethod` | enum? `TOKEN \| BOOKING_NUMBER \| REFERENCE` | FR-004. |
| `bookingId` | `Int?` → Booking, set null | |
| `error` | `String?` | Short reason; no message text. |
| `rawPayload` | `Json?/Bytes?` | Needed so the async task can parse; nulled when processing ends (success, ignore, final failure) and by the purge job. Excluded from every select used by the admin page. |

State transitions: `QUEUED → PROCESSED` (message stored/command executed/notice sent), `QUEUED → IGNORED` (auto-reply, unknown stranger on number match, loop, duplicate), `QUEUED → FAILED` after the third failed attempt.

## Settings (no new columns)

- `User.metadata.bookingReplies?: boolean` (absent = on).
- `EventType.metadata.bookingReplies?: boolean` (absent = follows host).
- Effective enabled = flag `booking-replies` ∧ `BOOKING_REPLIES_INBOUND_DOMAIN` set ∧ host ≠ false ∧ eventType ≠ false.

## Derived / non-persistent

- **Sender identity** `{ role, email, attendeeId?, seatReferenceUid?, corroborated }` computed per inbound email (FR-008, FR-020).
- **Participants view** per viewer, produced by the visibility context (R-11).
- Notice rate limits and the daily relay cap use `rateLimit` and `BookingMessage.relayedAt`; nothing else stored.

## Booking audit

Add `EMAIL_REPLY` to the action source values; the actor is the sender's email. No new audit table.
