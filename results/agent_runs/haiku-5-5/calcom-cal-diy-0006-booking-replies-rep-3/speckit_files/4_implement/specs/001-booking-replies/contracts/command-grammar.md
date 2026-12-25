# Contract: Reply Command Grammar

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) (D-9)

This defines how a reply's text becomes a command or a message, who may run each command, and what each command does.

## Parsing

Input: the new text of a reply, after quoted history and standard signatures are removed (FR-005).

1. Take the first non-empty line of the new text.
2. Split off the first word (whitespace-delimited).
3. Compare that word case-insensitively against `CANCEL`, `CONFIRM`, `DECLINE` (FR-006). Only these three; no aliases (spec Assumptions: German and French aliases out of scope).
4. If it matches exactly: it is a command. For `CANCEL` and `DECLINE`, the reason is the rest of the first line, trimmed; empty reason is allowed where the existing action allows it, otherwise the reply is treated as a command with an empty reason and the existing validation applies (see Outcomes).
5. Otherwise: a message (FR-007).

| Input (first line) | Result | Source |
|---|---|---|
| `CANCEL feeling unwell` | Command CANCEL, reason `feeling unwell` | US2 scenario 4 |
| `DECLINE too busy that day` | Command DECLINE, reason `too busy that day` | US2 scenario 2 |
| `confirm` | Command CONFIRM | US2 scenario 7 |
| `Please cancel, I'm sick` | Message | US2 scenario 5 |
| `CANCELLED I am sick` | Message (first word is `CANCELLED`, not `CANCEL`) | US2 scenario 6 |
| `CONFIRM.` | Message (punctuation makes the word not an exact keyword; see note) | Decision D-9a below |
| `Tom is out Friday, can we move this?` | Message | US4 scenario 1 |
| Text with `CANCEL` only in a quoted line (`> CANCEL`) | Message (quoted text removed first) | Edge case: quoted commands ignored |

**Decision D-9a (punctuation)**: The spec says "first word is exactly a command keyword" (US2 scenario 6). A trailing full stop or comma is not part of the word, so `CONFIRM.` is treated as a message to avoid acting on ambiguous input. This is the stricter reading; it can be relaxed later with a spec change. Recorded here because it is a judgement call.

**Decision D-9b (empty first line)**: If the new text is empty after stripping, the reply has no new text and is not relayed (FR-028). The command parser is not run.

## Permission matrix

From FR-009 and FR-010, with the sender kinds from FR-008.

| Sender kind | Message | CANCEL | CONFIRM | DECLINE |
|---|---|---|---|---|
| `HOST` | Yes | Yes | Yes | Yes |
| `ATTENDEE`, `GUEST`, `SEAT_ATTENDEE` | Yes | Yes | No | No |
| `OUTSIDE` | Yes (host only) | No | No | No |

A command the sender may not use is handled as a message (FR-010). The saved message has `command = null`; the original keyword stays in the body.

Only the host may confirm or decline a booking that requires confirmation (FR-011). This is enforced in `BookingReplyCommandService` before calling the confirmation service, and again inside the confirmation service so the rule holds for any caller.

## Outcomes

| Command | Preconditions | Effect | Via |
|---|---|---|---|
| `CANCEL` | Sender permitted; booking not ended (except as stated); cancellation rules of the event type allow it | Cancels the booking (or, for a seat attendee on a seated event, only that seat). Cancellation reason = command reason. Cancelled-by = sender address. Same emails, calendar and webhook effects as the Cancel link. | `BookingCancelService` (existing), `actionSource` "email reply" (FR-020, FR-022, spec Assumptions) |
| `CONFIRM` | Sender is host; booking status is awaiting confirmation | Same effects as the Confirm button: attendee confirmation email, calendar event, webhooks (FR-021) | `BookingConfirmationService` (extracted in PR 2) |
| `DECLINE` | Sender is host; booking status is awaiting confirmation | Same effects as the Decline button, with reason = command reason (FR-021) | `BookingConfirmationService` (extracted in PR 2) |

Every applied command is recorded in the booking history with source "email reply" and the sender address (FR-022). Its result is stored on the message (`commandResult`).

### Failure cases (FR-023)

| Failure code | When | Sender receives | Action buttons |
|---|---|---|---|
| `BOOKING_ALREADY_ENDED` | CANCEL after booking end | Explanation with booking card | None |
| `NOT_AWAITING_CONFIRMATION` | CONFIRM / DECLINE when not awaiting confirmation (includes CONFIRM on an already confirmed booking) | Explanation with booking card | Host only, and only when booking still awaits confirmation: Confirm and Decline |
| `CANCELLATION_NOT_ALLOWED` | Cancellation rule or `disableCancelling` refuses | Explanation with booking card | None |
| `TYPO_KEYWORD` | Not used by the parser; a typo is simply a message. Listed so the implementer does not invent it. | n/a | n/a |
| `BOOKING_NOT_FOUND` | Token matched but booking gone | Treated as `NO_LONGER_ACCEPTS_REPLIES` (FR-024) | None |

Note on the typo edge case in the spec: "typo in the keyword" is handled as a plain message by the parser. The failure notice covers the other cases listed in the spec (ended booking, already confirmed, not permitted). No notice is sent for a plain message.

## Idempotency

A command runs at most once per provider message id (FR-027). The unique index on `InboundEmailRecord.providerMessageId` guards this. The command service also checks that the message does not already have a `commandResult` before running, so a retry of the task after a partial success does not cancel twice.

## Logging

Command outcomes are logged with booking id, command, sender kind and failure code. The reason text and the message body are not logged (FR-035).
