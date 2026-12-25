# Contract: Outgoing Reply Address and Relay Email

**Feature**: 001-booking-replies | Implements FR-001 to FR-003, FR-009 to FR-014, FR-028 | Plan slices 2, 4, 5

## Booking emails (outgoing, changed)

Applies to every booking email type: confirmation, reminder, reschedule, cancellation, request, and seat emails (FR-001, FR-002).

| Aspect | Rule |
|--------|------|
| From | Unchanged: the instance's configured sender address (FR-001). |
| Reply-To | `reply+<replyToken>@<BOOKING_REPLIES_INBOUND_DOMAIN>`. Present only when reply address exists (data-model "Derived rules"). Otherwise omitted (FR-028). |
| Subject | Existing subject plus suffix ` [#<booking.id>]` at the end (FR-003). Suffix is added only when the reply address exists. |
| Token | Same token for all booking emails of the same booking (FR-002). Generated on first send if missing. |

Implementation point: the header and subject are added once in `packages/emails/templates/_base-email.ts`, based on an optional `replyAddress` field passed from `packages/emails/email-manager.ts`. Templates do not each set headers.

## Relay email (outgoing, new)

Template: `packages/emails/templates/booking-reply-relay-email.ts`, a `BaseEmail` subclass. Sent once per recipient, with the sender excluded (FR-010).

| Aspect | Rule |
|--------|------|
| From name | `<sender name> via Cal.diy`. If the sender name is unknown, use the sender's address (FR-011). Sending address is the instance's configured sender (spec Assumptions, "Outgoing email"). |
| Reply-To | The booking's reply address (FR-011). |
| Subject | `Re: <booking title> [#<booking.id>]`. |
| Body, top | The reply text (after quote stripping). If truncated, a line: "This message was shortened to 10,000 characters." (spec Edge Cases). |
| Body, attachments | If any were dropped: "N attachment(s) were not included." (FR-024). |
| Body, card | Booking card: title, date and time in the recipient's time zone, location, and the links already used by the booking emails (FR-011). |
| Body, footer | "In this conversation:" line naming everyone who will see a reply (FR-011), filtered by visibility rules below. |

### Recipients

| Message from | Relayed to |
|--------------|------------|
| HOST | All attendees and guests on the booking. On a seated event, the seat attendees in the same time slot only. |
| ATTENDEE, GUEST, SEAT_ATTENDEE | Host, and all other participants on the booking. Seated: the host and other seat attendees in the same slot only (FR-012, US5-2). |
| OUTSIDE | Host only (FR-010, FR-037, US7-1). |

Recipients who have no email address are skipped. Recipients are de-duplicated by lower-cased address.

### Visibility rules (FR-014, FR-036)

Applied by `visibility.ts`, the same function used by the Conversation view.

| Viewer | Event type `seatsShowAttendees` on | Event type `seatsShowAttendees` off |
|--------|-------------------------------------|--------------------------------------|
| Host | Full names and addresses of all participants | Full names and addresses of all participants |
| Attendee / seat attendee | Names and addresses of seat attendees in the slot, as the event type already allows | Other seat attendees shown as "Another attendee". No addresses. |

The "In this conversation" line shows, for a non-host viewer with the setting off, the host and a count of other attendees, not addresses (US5-3).

A relayed message must never show a recipient anything beyond what their booking page already shows (SC-005). The test suite includes a seated booking with the setting off, checking that no other seat address appears in the relay body, the footer, or the Conversation response for that viewer.

## Relay failure and retries (FR-039)

- Message is saved before relay is enqueued. `BookingConversationMessage.relayed` is false until every recipient send succeeds.
- Task `booking-replies.relay-message`: `maxAttempts: 3`, exponential backoff, `randomize: true`.
- A failure of one recipient does not stop the others. A partial failure keeps `relayed = false` and retries only the failed recipients on the next attempt.
- After the final failure, the host sees a notice in the Conversation: "A reply could not be delivered by email." The message stays visible in the Conversation.

## Flood limit (FR-021)

If the booking already has 50 relayed messages today (UTC), the new message is saved with `relayed = false`. The host receives one notice: relaying is paused for this booking today. No relay email is sent.

## Auto-replies and loops (FR-020)

Inbound messages with `autoSubmitted = true`, bounce markers, or out-of-office markers are `IGNORED` and never relayed. Relay emails are sent with `Auto-Submitted: auto-generated`, so a responder receiving a relay will not reply to it in turn.

## Tests

- Relay recipients for each sender role, seated and non-seated.
- Visibility table, both settings, for both viewer types.
- Reply-To and subject suffix present when enabled, absent when host or event type setting is off (FR-028).
- Retry: two failures then success leaves message relayed; three failures leave `relayed = false` and the host notice.
- Flood: 50 relayed then 51st saved but not relayed.
- Body and attachment text appear as specified.
