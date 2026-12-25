# Contract: Reply Commands, Sender Rules and Notices

**Feature**: 001-booking-replies | **Plan**: [../plan.md](../plan.md) | **Spec**: [../spec.md](../spec.md)

This document is the behaviour contract for an inbound message once it has been normalised. Every rule is a pure decision made in `packages/features/booking-replies/lib/` before any state changes.

## 1. Decision order

For each inbound message, evaluate in this order and stop at the first terminal outcome:

1. **Auto-reply, out-of-office, bounce** (FR-028): → `IGNORED`. No save, no relay, no notice.
2. **Find the booking**:
   - Recipient matches `<replyToken>@<domain>` → booking found, `commandSource = REPLY_ADDRESS`.
   - Else subject contains `[#<bookingId>]` → booking found, `commandSource = FALLBACK`.
   - Else no reference → `REJECTED_NO_REFERENCE`. No notice (spec decision 6).
3. **Reply address is effective** (FR-017, FR-033): if the booking's host or event type has Booking Replies off, or the feature is off → send notice "This address no longer accepts replies" (FR-017). Save nothing, relay nothing → `NOTICE_SENT`.
4. **Strip history and extract command**: quoted history and signature removed (FR-006). If no text remains → `IGNORED` (edge case). Command extracted per the grammar in §2.
5. **Identify sender** (FR-009, §3).
6. **Command allowed?** (FR-011, §4). If not, the text is saved and relayed as a message and the sender gets a notice (FR-008, FR-012). Both apply (spec decision 5).
7. **Run command** through the existing use case, or save the message.
8. **Save message** with sender, type, time, text, command outcome (FR-018).
9. **Relay** (FR-020 to FR-024) unless capped or the booking is cancelled.

Messages from an outside address are never relayed to attendees (FR-020).

## 2. Command grammar (FR-007, FR-044)

- Look at the first non-empty line of the stripped text.
- Split on the first whitespace. The first token, with trailing punctuation removed (`.`, `!`, `,`, `;`, `:`), compared case-insensitively to exactly one of `CANCEL`, `CONFIRM`, `DECLINE`.
- For `CANCEL` and `DECLINE`, the rest of the first line, trimmed, is the reason, truncated to 500 characters. Empty reason is allowed (stored as null).
- `CONFIRM` takes no reason; any text after it on the first line is ignored as part of the command line and kept in the message.
- Anything else is a message.

| Input (first line) | Result |
|---|---|
| `CANCEL feeling unwell` | Command CANCEL, reason `feeling unwell` |
| `cancel.` | Command CANCEL, no reason |
| `Decline too busy that week` | Command DECLINE, reason `too busy that week` |
| `CONFIRM` | Command CONFIRM |
| `Confirmed, thanks` | Message (first token `Confirmed,` after punctuation strip is `Confirmed`) |
| `CANCLE` | Message |
| `Cancellation please` | Message |
| `reschedule please` | Message |
| `ABSAGEN` | Message (aliases are out of scope) |

## 3. Sender types (FR-009)

Evaluated in this order; first match wins:

1. **HOST**: From equals the booking organizer's account email or a `VerifiedEmail` of that user.
2. **ATTENDEE**: From equals an `Attendee.email` on the booking that is not a seat.
3. **SEAT_ATTENDEE**: From equals an attendee on one of the booking's seats.
4. **GUEST**: From equals a guest email on the booking.
5. **OUTSIDE**: Anything else.

When a sender matches both HOST and an attendee, the sender is HOST (spec edge case). When a seat sender matches more than one seat in the same seated event, the sender type is SEAT_ATTENDEE with `ambiguous = true`: messages allowed, commands refused (`REFUSED_AMBIGUOUS_SEAT`).

## 4. Who may run which command (FR-011, FR-043)

| Sender | CANCEL | CONFIRM | DECLINE |
|---|---|---|---|
| HOST | Yes (whole booking) | Yes | Yes |
| ATTENDEE | Yes (booking, non-seated) | No | No |
| SEAT_ATTENDEE | Yes (that seat only) | No | No |
| GUEST | Yes (booking) | No | No |
| OUTSIDE | No | No | No |

A command also requires `commandSource = REPLY_ADDRESS` (FR-010). A `FALLBACK` source never runs a command (FR-004) and yields `REFUSED_NO_REPLY_ADDRESS`.

## 5. Command outcomes (FR-015, FR-016)

| Outcome | When | Sender notice |
|---|---|---|
| `APPLIED` | Command ran successfully | No extra notice. The emails, calendar changes and webhooks of the action itself are sent as they are for the button. |
| `REFUSED_NOT_ALLOWED` | Sender type cannot run this command | Yes, with booking card |
| `REFUSED_NOT_WAITING` | CONFIRM/DECLINE when booking is not waiting for confirmation | Yes, with booking card |
| `REFUSED_ALREADY_DONE` | CONFIRM on a confirmed booking, or CANCEL on a cancelled one | Yes, with booking card |
| `REFUSED_ENDED` | Booking has ended (past end time) | Yes, with booking card |
| `REFUSED_AMBIGUOUS_SEAT` | Seat sender matched more than one seat | Yes, asks the sender to use their seat's own link |
| `REFUSED_NO_REPLY_ADDRESS` | Command arrived via fallback match | Yes, asks the sender to reply to the email with the address shown |

Refused on a booking still waiting for confirmation: the host's notice includes **Confirm** and **Decline** controls (FR-016, US3-5). The controls link to the same actions the request email already uses.

Past bookings that are not cancelled: the command is refused with a notice; the message is still accepted (spec edge case).

A message for a cancelled booking is saved and relayed; no command runs (spec edge case).

## 6. Race handling

CONFIRM and DECLINE use the extracted `confirmOrDecline` use case, whose status change is conditional on the booking still waiting (`WHERE status = PENDING` or equivalent). If the web app confirmed first, the second caller sees the booking already confirmed and returns `REFUSED_ALREADY_DONE`. No duplicate emails, webhooks or refunds (spec edge case).

## 7. Relay rules (FR-020 to FR-024, FR-042)

| Sender | Recipients |
|---|---|
| HOST message (web app or reply) | Every attendee and seat attendee on the booking, excluding the sender. With Show attendees off, each seat attendee receives it. The "In this conversation" list shows only the host and the sender. |
| Attendee, guest or seat attendee message, Show attendees **on** | Host, and all other attendees and seat attendees in the slot. |
| Attendee, guest or seat attendee message, Show attendees **off** | Host only. Seat attendees never see each other. |
| OUTSIDE message | Host only (FR-020). |
| Any message on a cancelled booking | Saved and relayed (so people can say why); no command runs. |

Relay email:
- `From`: `"<sender name> via Cal.diy" <serverConfig.from>` (FR-021).
- `To`: exactly one recipient per email (FR-022).
- `Reply-To`: the booking's reply address, so the reply continues the same Conversation.
- `Auto-Submitted: auto-generated`.
- Body: message text, booking card (title, time, location, links), and an "In this conversation" line listing the name and email of the people who receive this email (FR-021, FR-042).

Daily cap (FR-027): if the booking already has 50 relayed messages in the last 24 hours, the message is saved with `notRelayedReason = CAP_EXCEEDED` and shown to the host, and no email is sent.

## 8. Notices (FR-016, FR-017)

Notices are emails to the one sender, one per refused or unknown reply, using `BaseEmail`. Each contains:

- A short reason from the outcome table.
- The booking card.
- For a host on a waiting booking: Confirm and Decline controls.

Fixed notice for an unknown or disabled reply address (FR-017): **"This address no longer accepts replies."** The text lives in `packages/i18n/locales/en/common.json`, with a key, not inline.

No notice is sent for `IGNORED` or `REJECTED_NO_REFERENCE`, to prevent reply loops (spec decision 6).

## 9. Audit (FR-015)

Every command that reaches a state-changing use case records a `BookingAudit` row with `source = REPLY` and the sender's address as actor (GUEST or ATTENDEE, or USER for a host with an account). Refused commands are recorded in `BookingConversationMessage.commandOutcome`, not in the booking history, because nothing changed.

## 10. Limits

| Limit | Value | Source |
|---|---|---|
| Stored message text | 10,000 characters | FR-026 |
| CANCEL / DECLINE reason | 500 characters | FR-007, spec decision 10 |
| Relayed messages per booking per 24 h | 50 | FR-027 |
| Attachments | Dropped, count stored | FR-025 |
