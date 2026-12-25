# Contract: Reply Keywords and Command Results

**Feature**: 001-booking-replies | Implements FR-005 to FR-008, FR-015 to FR-019 | Plan slice 6 (grammar and quote stripping land in slice 4)

## Text preparation (FR-005)

1. Use `textBody`. If null, convert `htmlBody` to plain text (research R-4).
2. Remove quoted history: everything from the first line that starts a quote block. Recognised markers: lines beginning with `>`, `On <date> ... wrote:` (any language's "wrote" is not required), `-----Original Message-----`, `From: ... Sent: ...` header blocks, and the `<blockquote>` boundary for HTML-derived text.
3. Remove a trailing signature: a line `-- ` (dash dash space) and everything after it.
4. Trim whitespace. The result is the **reply text**.
5. If the reply text is empty, do not relay. Send the sender the empty-reply notice (spec Edge Cases, "Empty reply").

Cut points are tested with fixture emails from Gmail, Outlook, Apple Mail and a plain-text client.

## Keyword grammar (FR-006, spec Assumptions)

Let `first` be the first whitespace-delimited token of the reply text.

- A command is detected when `first`, uppercased, with trailing punctuation removed (`.`, `,`, `!`, `:`, `;`), equals `CANCEL`, `CONFIRM`, or `DECLINE`.
- `CANCELLING` and `CANCEL-ME` are not commands (the token must match exactly after punctuation removal).
- `reason` is the remainder of the first line after the keyword, trimmed. Empty string becomes `null`. Used for CANCEL and DECLINE only. For CONFIRM the remainder is ignored.
- The rest of the text (after the first line) is part of the saved message, not the reason.

Examples:

| Reply text | Command | Reason |
|------------|---------|--------|
| `CANCEL feeling unwell` | CANCEL | `feeling unwell` |
| `cancel` | CANCEL | null |
| `CANCEL. Sorry` | CANCEL | `Sorry` |
| `CANCELLING the meeting please` | none (message) | n/a |
| `DECLINE too busy that week` | DECLINE | `too busy that week` |
| `Running 10 minutes late` | none (message) | n/a |

## Authorisation (FR-008, FR-037)

| Sender role | Message | CANCEL | CONFIRM / DECLINE |
|-------------|---------|--------|-------------------|
| HOST | yes | yes | yes |
| ATTENDEE, GUEST, SEAT_ATTENDEE | yes | yes | no |
| OUTSIDE | yes (relayed to host only) | no | no |

A command from a sender who cannot use it is saved and relayed as a plain message. The sender is not told the command was refused (spec Edge Cases, "Command the sender cannot use").

## Execution

| Command | Result on success | Service called |
|---------|-------------------|----------------|
| CANCEL, booking | Booking cancelled. Usual cancellation emails and calendar updates. `cancelledBy` = sender address (FR-015). Reason = `reason`. | Existing `handleCancelBooking` (`packages/features/bookings/lib/handleCancelBooking.ts`) |
| CANCEL, seat attendee | Only that seat is cancelled (FR-016). | `cancelAttendeeSeat` (`packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts`) |
| CONFIRM | Booking confirmed. Usual confirmation and calendar actions (FR-017). | `handleConfirmation` (`packages/features/bookings/lib/handleConfirmation.ts`) |
| DECLINE | Booking declined with `reason` (FR-017). | Decline path of the same confirmation service, verify the exact export during tasks |

Each executed command:

- Writes a `BookingAudit` entry with source `EMAIL_REPLY` and actor = sender address (FR-018).
- Sets `commandType`, `commandResult`, `commandDetail` on the `BookingConversationMessage` (FR-018).
- Produces the same notifications and calendar state as the button in the email (SC-003). Tests compare the final booking state and the set of notifications with the button path.

## Failure replies (FR-019)

| `commandDetail` | Cause | Sender receives |
|-----------------|-------|-----------------|
| `BOOKING_ENDED` | CANCEL on a booking that has ended (US3-3) | Short explanation that it can no longer be cancelled. Nothing cancelled. |
| `ALREADY_CONFIRMED` | CONFIRM on a confirmed booking (US4-4) | Host receives "already confirmed" with the booking card. Nothing changes. |
| `SEAT_NOT_CANCELLABLE` | Seat cannot be cancelled alone (FR-016) | Explanation. Nothing cancelled. |
| `NOT_AWAITING_CONFIRMATION` | DECLINE or CONFIRM on a booking not waiting for confirmation | Explanation. If still waiting, include the original request card with Confirm and Decline actions. |
| `UNKNOWN_BOOKING` | Token matched but booking gone | Treated as no match. Sender gets the "no longer accepts replies" notice (FR-022). |

Rule: while the booking still waits for confirmation, the failure reply includes the request card with Confirm and Decline actions (FR-019).

## Result recorded on the message

`commandResult`:

- `EXECUTED`: command ran and succeeded.
- `REFUSED`: sender not allowed, or booking state does not allow it. The message is still saved and relayed as text only when the sender is not allowed (spec: "treated as a normal message"). For refusals due to booking state, the message is saved with `REFUSED` and the explanation is sent to the sender.
- `FAILED`: an unexpected error. Retried by the task. Final failure stays `FAILED` and the host sees a notice.
- `NOT_A_COMMAND`: plain message.

## Tests

- Grammar table above as unit tests (parameterised).
- Authorisation matrix as unit tests: every role against every command.
- Each EXECUTED path compared with the button path for final state and notifications (SC-003).
- Outside sender with `CONFIRM` leaves booking unchanged and relays to host only (US7-2).
