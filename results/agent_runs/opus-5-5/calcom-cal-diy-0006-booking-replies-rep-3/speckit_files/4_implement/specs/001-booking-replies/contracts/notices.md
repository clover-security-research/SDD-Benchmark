# Contract: Notice reason codes and Conversation system lines

**Covers**: FR-012, FR-015, FR-030, FR-033, D1, D5 · **Research**: R12, R17

## Notice reason codes (`commandRefusalReason` / `BookingReplyNoticeEmail.reason`)

| Code | Trigger | Recipient (always at address on file) | Confirm/Decline buttons? | i18n key |
|---|---|---|---|---|
| `misspelt_command` | first word within distance ≤ 2 of a keyword (e.g. `CONFRIM`) | recognised sender | host ∧ booking PENDING | `booking_replies_notice_misspelt_command` |
| `host_only` | CONFIRM/DECLINE from a non-host | recognised sender | **never** (non-host) | `booking_replies_notice_host_only` |
| `not_permitted` | command from `TEAM_MEMBER` | sender | never | `booking_replies_notice_not_permitted` |
| `already_confirmed` | CONFIRM on ACCEPTED | host | no | `booking_replies_notice_already_confirmed` |
| `not_pending` | DECLINE on non-PENDING | host | no | `booking_replies_notice_not_pending` |
| `booking_ended` | any command, `endTime < now` | recognised sender | no | `booking_replies_notice_booking_ended` |
| `booking_cancelled` | any command on CANCELLED | recognised sender | no | `booking_replies_notice_booking_cancelled` |
| `booking_rejected` | any command on REJECTED | recognised sender | no | `booking_replies_notice_booking_rejected` |
| `cancelling_disabled` | CANCEL with `eventType.disableCancelling` | recognised sender | no | `booking_replies_notice_cancelling_disabled` |
| `reason_required` | CANCEL without reason when required for this canceller | recognised sender | no | `booking_replies_notice_reason_required` |
| `multiple_seats` | CANCEL from an address on several seats | sender | no. Includes each seat's own Cancel link | `booking_replies_notice_multiple_seats` |
| `cancel_failed` / `confirm_failed` | the handler threw a business error | recognised sender | host ∧ PENDING (confirm only) | `booking_replies_notice_action_failed` |

Never sent: to `OUTSIDE` senders, to senders matched without a token, or in reply to automatic mail (FR-025, FR-030).

## FR-033 notice

- Trigger: an unknown token, or a matched booking where Booking Replies is off (host or event type).
- One per normalised sender address per UTC day (`BookingReplySenderNotice`). Not sent for automatic mail.
- Body: the `booking_replies_no_longer_accepts` text only. No title, time, people or links.

## Conversation system lines (rendered from message fields, not stored as text)

| Condition | Line (i18n) |
|---|---|
| `command=CANCEL, status=DONE` | "Cancelled by reply from {email}" / seat: "{email} cancelled their seat by reply" |
| `command=CONFIRM, status=DONE` | "Confirmed by reply from {email}" |
| `command=DECLINE, status=DONE` | "Declined by reply from {email}" |
| `status=AWAITING_LINK` | "Cancellation/Confirmation requested by reply, awaiting confirmation" |
| `status=REFUSED` | "{Command} by reply from {email} was not carried out: {reason}" (host view only) |
| `relayStatus=CAPPED` | "Relaying paused until tomorrow (UTC): this booking reached 50 messages today" (host view only) |
| `senderKind=OUTSIDE` | "from {email} (not on this booking)" (host view only) |
| `senderAuth≠PASS` (email) | "not verified" badge |
