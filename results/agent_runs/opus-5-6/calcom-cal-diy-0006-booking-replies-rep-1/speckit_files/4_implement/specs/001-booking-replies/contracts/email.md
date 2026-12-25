# Contract: Outgoing email

## All booking emails, while Booking Replies is active

| Part | Value |
|---|---|
| `Reply-To` | Only the recipient's own `reply+<token>@<domain>` |
| `From` | Unchanged |
| Subject | Existing subject, then ` [#<booking id>]`; not added twice |
| `References` | `<conversation-<threadKey>@<domain>>` |

When not active, or when the recipient has no current participant record, all four are exactly as today.

## Finding the recipient's record

- Host email: `HOST` address of `booking.userId`, only when the email goes to the organizer. Copies to team members use the attendee record with that email.
- Attendee email: by `calEvent.attendeeSeatId`, if that seat's attendee has the recipient's email; otherwise by email within the booking.
- If several attendee records share the email and no seat is known, no address is added. A wrong seat's address could cancel the wrong seat.

## New emails

All carry `Auto-Submitted: auto-generated` and `X-Auto-Response-Suppress: All`, are plain text plus HTML with all user text escaped, and are translated to the recipient's language where known.

| Email | To | Contains |
|---|---|---|
| Relayed message | Each other participant, individually | From name `<label> via Cal.diy`, text, attachment and shortening notes, booking card, "In this conversation" line |
| Host-only message | Host | As above, marked "not on this booking" with the sender's address, or "sender not verified". If the sender claims to be the host: how to post it from the panel |
| Command notice | Verified sender | What went wrong, booking card as that person may see it, exact keyword for a near miss, own Cancel link for `FEE_APPLIES` |
| Command notice, short | Outside or unverified sender at the reply's From | That the command was not carried out and that the message was passed on. No booking details, links or buttons |
| Finish the action | Claimed participant's address **on file** | Host: Confirm and Decline buttons, only while waiting for confirmation. Attendee: own Cancel link, one per seat |
| Address closed | From address | "This address no longer accepts replies" and nothing else |
| One booking at a time | From address | Asks to reply to one booking; no booking details |
| Daily limit reached | Host | Once per day per conversation |

The booking card reuses the existing `BaseScheduledEmail` components, built for one recipient: `attendeeSeatId` is that recipient's seat, and `attendees` contains only themselves in a hidden-attendee session. Confirm and Decline links are built only by the "Finish the action" email and existing request emails.

When both could apply, an unverified sender's "Finish the action" email replaces the short notice.

## Labels

| Viewer | Sender | Label |
|---|---|---|
| Host | Any | Name and address |
| Anyone else | Host | Host's name |
| Attendee, attendees visible | Attendee | Name |
| Seat attendee, attendees hidden | Another attendee | "An attendee" |
| Anyone else | Outside or unverified | Never shown |

"In this conversation" lists the names the viewer may see. In hidden-attendee sessions it names the host and the viewer, and says that other attendees also receive messages while names and addresses stay hidden, and that what the viewer writes is shared as written.
