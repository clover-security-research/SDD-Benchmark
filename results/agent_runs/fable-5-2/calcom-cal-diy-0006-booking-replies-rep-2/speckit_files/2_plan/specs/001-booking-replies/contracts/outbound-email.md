# Contract: Email the feature changes or sends

## 1. Existing booking emails (FR-001 to FR-004, FR-041, FR-043)

Applies to every template that descends from `AttendeeScheduledEmail` or `OrganizerScheduledEmail`, and to the four Cal Video recording and transcript templates.

| Field | Feature off for this booking | Feature on for this booking |
|---|---|---|
| `from` | unchanged | unchanged |
| `to` | unchanged | unchanged |
| `replyTo` | unchanged | `reply+<token>@<inbound domain>` and nothing else |
| `subject` | unchanged | `<today's subject> [#<booking id>]` |
| `messageId` | not set | `<br.<booking id>.<random>@<inbound domain>>` |
| body, calendar attachment | unchanged | unchanged |

"Feature on for this booking" means all of: flag `booking-replies` enabled globally; `BOOKING_REPLIES_INBOUND_DOMAIN` set; the booking owner's `allowBookingReplies` true; the event type's `bookingRepliesEnabled` true (a booking without an event type follows the owner's setting); not a platform booking.

With the feature off, the payload passed to the mailer is identical to today's.

All emails of one booking carry the same reply address, also after a reschedule. A failure while resolving the address leaves the email unchanged and does not stop it.

## 2. Relayed message: `BookingReplyRelayEmail` (FR-022 to FR-027, FR-034)

One email per recipient.

| Field | Value |
|---|---|
| `from` | `"<sender name> via Cal.diy" <EMAIL_FROM>`. Sender name as the recipient may see it ([reply-processing.md](./reply-processing.md) section 6); for an outside sender, the address. CR, LF, quotes and angle brackets are removed |
| `to` | the recipient's address from the database, alone |
| `cc`, `bcc` | never |
| `replyTo` | the booking's reply address |
| `subject` | `Re: <booking title> [#<booking id>]` |
| `messageId` | `<br.<booking id>.<random>@<inbound domain>>` |
| `inReplyTo`, `references` | the booking's previous feature message ids, for threading |
| Headers | `Auto-Submitted: auto-generated`, `X-Auto-Response-Suppress: All` |

Body, in this order, in HTML and in plain text:

1. For an outside sender, in the host's email only: a line that the sender is not on the booking, and where it applies that the sender could not be verified.
2. The message text, escaped. Notes for a cut message and for dropped attachments ("1 attachment was not included").
3. The booking card for this recipient: title, time in the recipient's time zone, location, and the recipient's own links (booking page; cancel and reschedule where their booking emails carry them, with their own seat reference on seated events). It is built from the same calendar-event data and components as that recipient's booking emails, so the same hiding rules apply (hidden organizer email, attendee list on seated events).
4. The "In this conversation" line for this recipient.

The relay never contains: the quoted history of the reply, another recipient's address in any header, Confirm or Decline links unless rule 3 below allows them.

## 3. Confirm and Decline links

Built only by `getConfirmDeclineLinks` in `packages/emails/lib/`, shared with the existing organizer request email. A template may render them only when both hold:

- the recipient is the booking owner, and the address is the owner's account email read from the database;
- the booking's status is `PENDING`.

They appear in: the existing organizer request and reminder emails (unchanged); the notice to the host for an unverified CONFIRM or DECLINE (FR-019); the notice to a verified host whose command failed while the booking still waits (FR-032). Nowhere else.

## 4. Notices: `BookingReplyNoticeEmail` (FR-019, FR-032, FR-033, FR-034)

All notices: `from` is the instance's normal sender, headers `Auto-Submitted: auto-replied` and `X-Auto-Response-Suppress: All`, the inbound message is never quoted.

| Kind | Recipient | Content | Limit |
|---|---|---|---|
| `NO_LONGER_ACCEPTS` | the From address of the reply | the fixed text "This address no longer accepts replies". No booking data, no links, no reply address, plain subject without a booking number | once per address per UTC day; 200 per hour for the instance |
| `COMMAND_UNVERIFIED` | the claimed person's address **on record** | that a reply asking to cancel / confirm / decline could not be verified; the booking card as their own emails show it; the links their own emails carry for that action (for the host and CONFIRM/DECLINE under rule 3) | three per booking, recipient and day |
| `COMMAND_FAILED` | the verified sender's address on record | why the command was not carried out; the booking card as their own emails show it; Confirm and Decline only under rule 3 | three per booking, recipient and day |

`NO_LONGER_ACCEPTS` is written in the instance's default language. The other notices use the recipient's language on record.

A notice is never sent in answer to automatic mail, and never to an address at the inbound domain or to the instance's own sending address.
